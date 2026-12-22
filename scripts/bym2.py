"""Modelo Poisson BYM2 (Riebler et al., 2016) por aproximación de Laplace anidada, la misma idea de INLA.

D_i ~ Poisson(E_i exp(eta_i)),  eta = alpha + X beta + b,  b = sigma (sqrt(1-phi) v + sqrt(phi) u*)
u*: ICAR escalado por componente conectado (media geométrica de sus varianzas marginales = 1, suma cero en cada componente).
Municipios sin vecinos: solo efecto no estructurado, con varianza sigma^2 (Freni-Sterrantino et al., 2018).
Previas: alpha ~ N(0, 10^2); beta ~ N(0, 2.5^2); sigma ~ Exp(tasa) con P(sigma > U) = 0.01 (previa de complejidad penalizada);
phi ~ Beta(0.5, 0.5). Los hiperparámetros se integran en una malla. Comprobado contra MCMC con Stan (scripts/bym2_stan.py).
"""
import numpy as np
from scipy.linalg import cho_factor, cho_solve, cholesky, solve_triangular
from scipy.optimize import minimize
from scipy.sparse.csgraph import connected_components
from scipy.special import gammaln, logsumexp


def estructura(W):
    """Covarianza ICAR escalada (densa), componente de cada municipio y factores de escala. W: adyacencia binaria simétrica."""
    W = W.tocsr().astype(float); assert abs(W - W.T).max() == 0 and set(np.unique(W.data)) <= {1.0} and W.diagonal().sum() == 0
    n = W.shape[0]; nc, lab = connected_components(W, directed=False); R = np.zeros((n, n)); esc = {}
    for c in range(nc):
        i = np.flatnonzero(lab == c)
        if len(i) == 1: continue
        A = W[i][:, i].toarray(); Q = np.diag(A.sum(1)) - A; J = np.ones_like(Q) / len(i); G = np.linalg.inv(Q + J) - J   # inversa generalizada con suma cero
        s = np.exp(np.log(np.diag(G)).mean()); esc[c] = s; R[np.ix_(i, i)] = G / s
    return R, lab, esc


class BYM2:
    def __init__(s, y, E, X, R, U=1.0, phi_ab=(.5, .5), modelo="bym2", sb=2.5):
        s.y, s.lE, s.n = np.asarray(y, float), np.log(np.asarray(E, float)), len(y); s.X = np.column_stack([np.ones(s.n)] + list(X)); s.p = s.X.shape[1]
        s.V = np.diag([100.] + [sb ** 2] * (s.p - 1)); s.XVX = s.X @ s.V @ s.X.T; s.R = R; s.isla = np.diag(R) == 0; s.tasa = -np.log(.01) / U; s.ab = phi_ab; s.modelo = modelo; s.f0 = np.log((s.y + .5) / np.exp(s.lE)); s.cte = (s.y * s.lE - gammaln(s.y + 1)).sum()

    def K(s, sig, phi):
        d = np.where(s.isla, 1., 1 - phi); return sig ** 2 * (np.diag(d) + phi * s.R) + s.XVX

    def laplace(s, sig, phi):
        """Moda de eta y log verosimilitud marginal aproximada (Rasmussen y Williams, algoritmo 3.1)."""
        K = s.K(sig, phi); f = s.f0.copy(); ant = -np.inf
        for _ in range(60):
            mu = np.exp(np.clip(s.lE + f, -30, 30)); w = np.sqrt(mu); L = cholesky(np.eye(s.n) + w[:, None] * K * w, lower=True, overwrite_a=True, check_finite=False)
            b = mu * f + s.y - mu; a = b - w * cho_solve((L, True), w * (K @ b), check_finite=False); f = K @ a; ob = -.5 * a @ f + (s.y * f - np.exp(s.lE + f)).sum()
            if abs(ob - ant) < 1e-7: break
            ant = ob
        s.f0 = f; return f, a, ob - np.log(np.diag(L)).sum() + s.cte, K

    def lpost(s, th):
        sig, phi = np.exp(th[0]), 1 / (1 + np.exp(-th[1])); a, b = s.ab
        pr = np.log(s.tasa) - s.tasa * sig + th[0]
        if s.modelo == "bym2": pr += a * np.log(phi) + b * np.log1p(-phi)      # incluye el jacobiano de logit(phi)
        return s.laplace(sig, phi if s.modelo == "bym2" else 0.)[2] + pr

    def ajustar(s, detalle=False, malla=5):
        if s.modelo == "bym2":
            o = minimize(lambda t: -s.lpost(t), [np.log(.4), .5], method="Nelder-Mead", options={"xatol": .02, "fatol": .02, "initial_simplex": [[-.9, .5], [-.6, .5], [-.9, 1.3]]}); c = o.x; h = np.array([.05, .3]); f0 = -o.fun
            H = np.zeros((2, 2)); g = lambda i, j: s.lpost(c + h * [i, j])
            H[0, 0] = -(g(1, 0) + g(-1, 0) - 2 * f0) / h[0] ** 2; H[1, 1] = -(g(0, 1) + g(0, -1) - 2 * f0) / h[1] ** 2; H[0, 1] = H[1, 0] = -(g(1, 1) + g(-1, -1) - g(1, -1) - g(-1, 1)) / (4 * h[0] * h[1])
            v, P = np.linalg.eigh(H); T = P / np.sqrt(np.maximum(v, 1e-2)); q = np.linspace(-2.6, 2.6, malla); PT = [c + T @ [i, j] for i in q for j in q]
        else:
            o = minimize(lambda t: -s.lpost([t[0], 0]), [np.log(.4)], method="Nelder-Mead", options={"xatol": .01, "fatol": .01}); c = [o.x[0], 0.]; h = .05; f0 = -o.fun; H = -(s.lpost([c[0] + h, 0]) + s.lpost([c[0] - h, 0]) - 2 * f0) / h ** 2; PT = [np.array([c[0] + q / np.sqrt(H), 0.]) for q in np.linspace(-2.6, 2.6, malla)]
        lp, B, C, F, D = [], [], [], [], []
        for t in PT:
            sig, phi = np.exp(t[0]), (1 / (1 + np.exp(-t[1])) if s.modelo == "bym2" else 0.); lp.append(s.lpost(t)); f, a, _, K = s.laplace(sig, phi)
            mu = np.exp(s.lE + f); L = cho_factor(K + np.diag(1 / mu), lower=True, check_finite=False); VX = s.V @ s.X.T
            B.append(VX @ a); C.append(s.V - VX @ cho_solve(L, VX.T)); F.append(f)
            if detalle: Li = solve_triangular(L[0], K, lower=True); D.append(np.diag(K) - (Li ** 2).sum(0))
        lp = np.array(lp); w = np.exp(lp - logsumexp(lp)); s.w, s.PT, s.B, s.C, s.F, s.D = w, np.array(PT), np.array(B), np.array(C), np.array(F), np.array(D)
        rng = np.random.default_rng(2022); k = rng.choice(len(w), 40000, p=w); s.beta = np.array([rng.normal(size=s.p) for _ in range(0)]) if 0 else np.empty((40000, s.p))
        for j in np.unique(k): m = k == j; s.beta[m] = rng.multivariate_normal(s.B[j], (s.C[j] + s.C[j].T) / 2, m.sum())
        s.th = s.PT[k] + rng.uniform(-.5, .5, (40000, 1)) * 0; s.lml = logsumexp(lp); s.eta = w @ s.F; return s

    def resumen(s, j=1):
        q = np.quantile(np.exp(s.beta[:, j]), [.5, .025, .975]); sg = np.exp(s.PT[:, 0]); ph = 1 / (1 + np.exp(-s.PT[:, 1])) if s.modelo == "bym2" else np.zeros(len(sg)); cq = lambda v: np.interp([.025, .975], np.cumsum(s.w[np.argsort(v)]) - s.w[np.argsort(v)] / 2, np.sort(v))
        return {"razon": q[0], "li": q[1], "ls": q[2], "p_mayor_1": (s.beta[:, j] > 0).mean(), "sigma": s.w @ sg, "sigma_li": cq(sg)[0], "sigma_ls": cq(sg)[1], "phi": s.w @ ph, "phi_li": cq(ph)[0], "phi_ls": cq(ph)[1], "lml": s.lml}
