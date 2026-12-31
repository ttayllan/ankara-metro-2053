/* City-wide choice of destination, mode and stations.
   Every zone's trips go to all other zones by rail, car or bus. Rail is reached on foot or by bus (access), or by car at a park-and-ride station.
   Costs are weighted minutes. Rail routes over the possible stations are combined with a logit of scale mu, so all of them are sums of products:
   T, ac, ec and pc hold exp(-mu * minutes). Two periods: 0 rush hours, 1 the rest of the week. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define AR 6
#define ZO 12
void choose(int nz, int ns, int K, int KP, const int *as, const float *ac, const float *ab, const int *es, const float *ec, const float *eb, const int *ps, const float *pc, const float *T,
            const uint16_t *L, const float *mi, const float *mi0, const uint16_t *B, float busdelay, float busx, const float *carx, float carkm,
            float theta, float mu, float K0, float K1, float par, float ob, const float *A0, const float *ref, const float *gen, const float *gen1, int np, const float *O, const float *own, const float *A, const float *beta, const float *sig, const int *dom,
            double *Q, double *QP, double *att, double *rush, double *carkms, double *zout, double *walkin, double *walkout, double *busin, double *busout, double *pstat, double *comp, double *fresh)
{
  float th = theta / mu, e0 = expf(-K0), e1 = expf(-K1), eo = expf(-theta * ob);
  #pragma omp parallel
  {
    long ss = (long)ns * ns; double *q = calloc(np * ss, 8), *qp = calloc(np * ss, 8), *at = calloc((long)np * nz, 8), *ru = calloc(np * 2, 8), *ck = calloc(2 * AR, 8), *wi = calloc(ns, 8), *wo = calloc(ns, 8), *bi = calloc(ns, 8), *bo = calloc(ns, 8), *pp = calloc(np * 4, 8), fr = 0;
    float *EG = malloc(2 * ns * 4), *EP = malloc(2 * ns * 4), *H = malloc((size_t)2 * np * ns * 4), *HP = malloc((size_t)2 * np * ns * 4);
    #define F(n) float *n = aligned_alloc(64, ((size_t)2 * nz * 4 + 63) / 64 * 64)
    F(rx); F(px); F(ur); F(up); F(uc); F(ub); F(s1); F(s0); F(cr); F(cc); F(cb); F(km); F(w1); F(w0); F(z); F(zp); F(cf); F(dt);
    #pragma omp for schedule(dynamic, 8)
    for (int i = 0; i < nz; i++) {
      double any = 0; for (int p = 0; p < np; p++) any += O[(long)p * nz + i]; if (any <= 0) continue;
      memset(EG, 0, 2 * ns * 4); memset(EP, 0, 2 * ns * 4); memset(H, 0, (size_t)2 * np * ns * 4); memset(HP, 0, (size_t)2 * np * ns * 4);
      int hp = 0;
      for (int d = 0; d < 2; d++) {
        for (int k = 0; k < K; k++) { float a = ac[(long)i * K + k]; if (a <= 0) continue; const float *t = T + d * ss + (long)as[(long)i * K + k] * ns; float *g = EG + d * ns; for (int s = 0; s < ns; s++) g[s] += a * t[s]; }
        for (int k = 0; k < KP; k++) { float a = pc[(long)i * KP + k]; if (a <= 0) continue; hp = 1; const float *t = T + d * ss + (long)ps[(long)i * KP + k] * ns; float *g = EP + d * ns; for (int s = 0; s < ns; s++) g[s] += a * t[s]; }
      }
      const uint16_t *l = L + (long)i * nz * AR;
      for (int j = 0; j < nz; j++) { float v = 0; for (int a = 0; a < AR; a++) v += l[(long)j * AR + a]; km[j] = v * .01f; }
      for (int d = 0; d < 2; d++) {
        float *R = rx + d * nz, *P = px + d * nz, *U = ur + d * nz, *V = up + d * nz, *C = uc + d * nz, *W = ub + d * nz, *S1 = s1 + d * nz, *S0 = s0 + d * nz, *GR = cr + d * nz, *GC = cc + d * nz, *GB = cb + d * nz;
        const float *g = EG + d * ns, *h = EP + d * ns, *m = mi + d * (AR + 1), *n = mi0 + d * (AR + 1); const uint16_t *b = B + (long)d * nz * nz + (long)i * nz;
        for (int j = 0; j < nz; j++) { float r = 0, p = 0; const int *e = es + (long)j * K; const float *c = ec + (long)j * K; for (int k = 0; k < K; k++) { r += g[e[k]] * c[k]; p += h[e[k]] * c[k]; } R[j] = r + 1e-30f; P[j] = p; }
        for (int j = 0; j < nz; j++) {
          float t = m[AR], t0 = n[AR]; for (int a = 0; a < AR; a++) { t += l[(long)j * AR + a] * .01f * m[a]; t0 += l[(long)j * AR + a] * .01f * n[a]; }
          dt[d * (long)nz + j] = t; GC[j] = t + carx[(long)d * nz + j] + carkm * km[j]; GB[j] = b[j] * .01f + busx + busdelay * (t - t0);
        }
        #pragma omp simd
        for (int j = 0; j < nz; j++) {
          float gr = -logf(R[j]) / mu, x = (GB[j] - gr) * .1f + .5f; x = x < 0 ? 0 : x > 1 ? 1 : x; float bb = GB[j] + par * x; GR[j] = gr;
          U[j] = powf(R[j], th) * e0; V[j] = powf(R[j] + P[j], th) * e0; C[j] = expf(-theta * GC[j]) * e1; W[j] = expf(-theta * bb); S1[j] = V[j] + C[j] + eo * W[j]; S0[j] = U[j] + W[j];
        }
      }
      for (int p = 0; p < np; p++) {
        float o = O[(long)p * nz + i]; if (o <= 0) continue; float ow = own[(long)p * nz + i], x = beta[p] / theta; const float *a = A + (long)p * nz, *S1 = s1 + dom[p] * nz, *S0 = s0 + dom[p] * nz; const float *a0 = A0 + (long)p * nz; float t1 = 0, t0 = 0, u1 = 0, u0 = 0;
        #pragma omp simd reduction(+:t1,t0,u1,u0)
        for (int j = 0; j < nz; j++) { float y1 = powf(S1[j], x), y0 = powf(S0[j], x); w1[j] = a[j] * y1; w0[j] = a[j] * y0; t1 += w1[j]; t0 += w0[j]; u1 += a0[j] * y1; u0 += a0[j] * y0; }
        long ri = ((long)p * nz + i) * 2; comp[ri] = u1; comp[ri + 1] = u0; float g1 = 1, g0 = 1;                 /* more trips where getting about has become easier than on today's network, fewer where harder */
        if (ref && ref[ri] > 0) { g1 = powf(u1 / ref[ri], gen1[p]); g0 = powf(u0 / ref[ri + 1], gen[p]); g1 = g1 < .7f ? .7f : g1 > 1.7f ? 1.7f : g1; g0 = g0 < .7f ? .7f : g0 > 1.7f ? 1.7f : g0; }
        float n1 = o * ow * g1 / t1, n0 = o * (1 - ow) * g0 / t0; double *aa = at + (long)p * nz;
        for (int j = 0; j < nz; j++) { w1[j] *= n1; w0[j] *= n0; aa[j] += w1[j] + w0[j]; }
        { double k_ = 0; for (int j = 0; j < nz; j++) k_ += (w1[j] + w0[j]) * km[j]; pp[p * 4] += o * (ow * g1 + (1 - ow) * g0); pp[p * 4 + 1] += k_; }
        for (int d = 0; d < 2; d++) {
          float sg = d ? 1 - sig[p] : sig[p]; const float *R = rx + d * nz, *P = px + d * nz, *U = ur + d * nz, *V = up + d * nz, *C = uc + d * nz, *W = ub + d * nz, *T1 = s1 + d * nz, *T0 = s0 + d * nz, *GR = cr + d * nz, *GC = cc + d * nz, *GB = cb + d * nz;
          double tr = 0, tp = 0, tc = 0, tb = 0, mr = 0, mc = 0, mb = 0, fa = 0, dr = 0, kr = 0, nw = 0; float *Z = z + d * nz, *Y = zp + d * nz;
          #pragma omp simd reduction(+:tr,tp,tc,tb,mr,mc,mb,fa,dr,kr,nw)
          for (int j = 0; j < nz; j++) {
            float v1 = w1[j] * sg, v0 = w0[j] * sg, a1 = v1 * V[j] / T1[j], sum = R[j] + P[j], rp = a1 * P[j] / sum, a_0 = v0 * U[j] / T0[j], r = a1 - rp + a_0, c = v1 * C[j] / T1[j], b = v1 * eo * W[j] / T1[j] + v0 * W[j] / T0[j], al = r + rp;
            Z[j] = r / R[j]; Y[j] = P[j] > 0 ? rp / P[j] : 0; cf[j] = c; tr += r; tp += rp; tc += c; tb += b; mr += al * GR[j]; mc += al * GC[j]; mb += al * GB[j]; fa += GR[j] < GC[j] ? al : 0; dr += a1 * C[j] / (C[j] + eo * W[j]); nw += a1 * (1 - 1 / g1) + a_0 * (1 - 1 / g0); kr += al * km[j];
          }
          double *zo = zout + (long)i * ZO; zo[0] += tr; zo[1] += tp; zo[2] += tc; zo[3] += tb; zo[4] += mr; zo[5] += mc; zo[6] += mb; zo[7] += fa; zo[8] += dr; zo[9] += kr; fr += nw; ru[p * 2 + d] += tr + tp; { double m_ = 0; const float *q_ = dt + d * (long)nz; for (int j = 0; j < nz; j++) m_ += cf[j] * q_[j]; pp[p * 4 + 2] += tc; pp[p * 4 + 3] += m_; }
          for (int a_ = 0; a_ < AR; a_++) { float s = 0; for (int j = 0; j < nz; j++) s += cf[j] * l[(long)j * AR + a_]; ck[d * AR + a_] += s * .01; }
          float *h = H + ((long)d * np + p) * ns, *hq = HP + ((long)d * np + p) * ns; const float *g = EG + d * ns, *gp = EP + d * ns;
          for (int j = 0; j < nz; j++) { const int *e = es + (long)j * K; const float *c = ec + (long)j * K, *x_ = eb + (long)j * K; for (int k = 0; k < K; k++) { float f = Z[j] * c[k]; h[e[k]] += f; float y = Y[j] * c[k]; hq[e[k]] += y; float all = f * g[e[k]] + y * gp[e[k]]; bo[e[k]] += all * x_[k]; wo[e[k]] += all * (1 - x_[k]); } }
        }
      }
      for (int d = 0; d < 2; d++) for (int p = 0; p < np; p++) {
        if (O[(long)p * nz + i] <= 0) continue; const float *h = H + ((long)d * np + p) * ns, *hq = HP + ((long)d * np + p) * ns;
        for (int k = 0; k < K; k++) { float a = ac[(long)i * K + k]; if (a <= 0) continue; int s = as[(long)i * K + k]; const float *t = T + d * ss + (long)s * ns; double *o = q + p * ss + (long)s * ns, sum = 0; for (int e = 0; e < ns; e++) { float f = h[e] * a * t[e]; o[e] += f; sum += f; } bi[s] += sum * ab[(long)i * K + k]; wi[s] += sum * (1 - ab[(long)i * K + k]); }
        if (hp) for (int k = 0; k < KP; k++) { float a = pc[(long)i * KP + k]; if (a <= 0) continue; int s = ps[(long)i * KP + k]; const float *t = T + d * ss + (long)s * ns; double *o = qp + p * ss + (long)s * ns; for (int e = 0; e < ns; e++) o[e] += hq[e] * a * t[e]; }
      }
    }
    #pragma omp critical
    { *fresh += fr; for (long x = 0; x < np * ss; x++) { Q[x] += q[x]; QP[x] += qp[x]; } for (long x = 0; x < (long)np * nz; x++) att[x] += at[x]; for (int x = 0; x < np * 2; x++) rush[x] += ru[x]; for (int x = 0; x < np * 4; x++) pstat[x] += pp[x]; for (int x = 0; x < 2 * AR; x++) carkms[x] += ck[x]; for (int s = 0; s < ns; s++) { walkin[s] += wi[s]; walkout[s] += wo[s]; busin[s] += bi[s]; busout[s] += bo[s]; } }
    free(q); free(qp); free(at); free(ru); free(ck); free(wi); free(wo); free(bi); free(bo); free(pp); free(EG); free(EP); free(H); free(HP); free(rx); free(px); free(ur); free(up); free(uc); free(ub); free(s1); free(s0); free(cr); free(cc); free(cb); free(km); free(w1); free(w0); free(z); free(zp); free(cf); free(dt);
  }
}

/* Today's buses, by rounds: each round rides one bus from every stop reached so far. cost: weighted minutes (walks and waits doubled).
   Routes: rs[r]..rs[r+1] are the places in st (stop), tm (minutes from the start) and wt (minutes of waiting there, with all lines that go the same way). */
void buses(int nz, int nst, int nr, const int *rs, const int *st, const float *tm, const float *wt, const int *zo, const int *zs, const float *zw, const int *fo, const int *fs, const float *fw,
           int no, const int *oo, const int *os, const float *ow, float change, int rounds, float *D, float *one)
{
  #pragma omp parallel
  {
    float *c0 = malloc(nst * 4), *c1 = malloc(nst * 4), *best = malloc(nst * 4);
    #pragma omp for schedule(dynamic, 8)
    for (int i = 0; i < nz; i++) {
      for (int s = 0; s < nst; s++) c0[s] = best[s] = 1e9f; for (int k = zo[i]; k < zo[i + 1]; k++) c0[zs[k]] = 2 * zw[k];
      for (int g = 0; g < rounds; g++) {
        for (int s = 0; s < nst; s++) c1[s] = 1e9f;
        for (int r = 0; r < nr; r++) { float b = 1e9f; for (int k = rs[r]; k < rs[r + 1]; k++) { int s = st[k]; if (b + tm[k] < c1[s]) c1[s] = b + tm[k]; float x = c0[s] + 2 * wt[k] - tm[k]; if (x < b && c0[s] < 1e8f) b = x; } }
        if (!g) for (int o = 0; o < no; o++) { float b = 1e9f; for (int k = oo[o]; k < oo[o + 1]; k++) { float x = c1[os[k]] + 2 * ow[k]; if (x < b) b = x; } one[(long)i * no + o] = b; }
        for (int s = 0; s < nst; s++) if (c1[s] < best[s]) best[s] = c1[s];
        if (g + 1 < rounds) { for (int s = 0; s < nst; s++) c0[s] = 1e9f; for (int s = 0; s < nst; s++) if (c1[s] < 1e8f) for (int k = fo[s]; k < fo[s + 1]; k++) { float x = c1[s] + 2 * fw[k] + change; if (x < c0[fs[k]]) c0[fs[k]] = x; } }
      }
      for (int j = 0; j < nz; j++) { float b = 1e9f; for (int k = zo[j]; k < zo[j + 1]; k++) { float x = best[zs[k]] + 2 * zw[k]; if (x < b) b = x; } D[(long)i * nz + j] = b; }
    }
    free(c0); free(c1); free(best);
  }
}
