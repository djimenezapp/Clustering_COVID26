/* Remuestrea pacientes con reemplazo dentro de cada estrato (municipio x año) y suma cinco indicadores por municipio.
   gcc -O3 -march=native -shared -fPIC -o remuestreo.so remuestreo.c */
#include <stdint.h>
static inline uint64_t rot(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
void remuestra(uint64_t semilla, int64_t ns, const int64_t *ini, const int32_t *mun, const uint8_t *pac, double *S)
{   /* pac: 5 bytes por paciente (edad, comorbilidades, severidad, alta, defunción), ordenados por estrato */
    uint64_t s[4], z = semilla;
    for (int i = 0; i < 4; i++) { z += 0x9e3779b97f4a7c15ULL; uint64_t y = z; y = (y ^ (y >> 30)) * 0xbf58476d1ce4e5b9ULL; y = (y ^ (y >> 27)) * 0x94d049bb133111ebULL; s[i] = y ^ (y >> 31); }
    for (int64_t e = 0; e < ns; e++) {
        int64_t a = ini[e], n = ini[e + 1] - a; int64_t t[5] = {0};
        for (int64_t k = 0; k < n; k++) {
            uint64_t r = rot(s[1] * 5, 7) * 9, q = s[1] << 17; s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= q; s[3] = rot(s[3], 45);
            const uint8_t *p = pac + 5 * (a + (int64_t)(((__uint128_t)r * (uint64_t)n) >> 64)); for (int j = 0; j < 5; j++) t[j] += p[j];
        }
        for (int j = 0; j < 5; j++) S[5 * mun[e] + j] += (double)t[j];
    }
}
