// BYM2 (Riebler et al., 2016; Morris et al., 2019). Comprobación por MCMC de scripts/bym2.py.
// Parametrización centrada en el efecto total: con conteos grandes mezcla mejor que la no centrada.
data { int n; int m; array[m] int a; array[m] int b; array[n] int y; vector[n] lE; int p; matrix[n, p] X; int nc; array[n] int comp; vector[n] esc; vector[n] isla; vector[nc] tam; real tasa; }
parameters { real alpha; vector[p] beta; real<lower=0> sigma; real<lower=0, upper=1> phi; vector[n] u; vector[n] eta; }
model {
  vector[n] ds; vector[nc] su = rep_vector(0, nc);
  target += -0.5 * dot_self(u[a] - u[b]);
  for (i in 1:n) { su[comp[i]] += u[i]; if (isla[i] == 1) u[i] ~ std_normal(); ds[i] = isla[i] == 1 ? sigma : sigma * sqrt(1 - phi); }
  for (c in 1:nc) if (tam[c] > 1) su[c] ~ normal(0, 0.001 * tam[c]);
  alpha ~ normal(0, 10); beta ~ normal(0, 2.5); sigma ~ exponential(tasa); phi ~ beta(0.5, 0.5);
  eta ~ normal(alpha + X * beta + sigma * sqrt(phi) * (u ./ sqrt(esc)) .* (1 - isla), ds);
  y ~ poisson_log(lE + eta);
}
