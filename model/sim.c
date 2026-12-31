/* Schedule-based simulation: every trip starts at a minute of the day, takes the best route in the timetable, and loads the trains it rides.
   The best route has the earliest arrival after adding a penalty for every change. One backward scan of the day's trains per destination finds
   the best routes from every station at every minute (profile connection scan); a forward scan then puts the riders on the trains. Times in minutes. */
#include <stdlib.h>
#include <string.h>
#define INF 1e9f
typedef struct { float dep, arr, ex; int fr, to, trip, pos; } Con;       /* sorted by departure; pos = place of the connection in its trip's row of the load array; ex = minutes that crowding adds to it in riders' eyes */
typedef struct { float dep, cost, end, ex; int n, con; } Entry;          /* a train worth boarding: departure, arrival with penalties, end = departure + minutes on board and changing, changes */
typedef struct { float cost, end, ex; int n; } Trip;
enum { STAY = -1, ARRIVE = -2 };

static inline const Entry *next_train(const Entry *base, const Entry *top, float t) { while (--top >= base) if (top->dep >= t) return top; return 0; }

void sim(int n, const float *dep, const float *arr, const int *fr, const int *to, const int *trip, const int *pos, int ntrip, int npos, int ns,
         int nlink, const int *la, const int *lb, const float *lt, const float *change, float penalty, float cap_wait, int nt, const float *t0, int nk, const float *skimw, const float *extra, int nm, const float *pf,
         const double *Q, int doload, double *T, double *RIDE, double *WT, double *NCH, double *XT, float *board, float *alight, float *first, double *chg, double *unserved, double *tot)
{
  Con *S = malloc((size_t)n * sizeof(Con)); int *off = calloc(ns + 1, 4); float step = nt > 1 ? t0[1] - t0[0] : 0; int skim = 0; for (int k = 0; k < nt * nk; k++) skim |= skimw[k] > 0;
  for (int c = 0; c < n; c++) { S[c] = (Con){dep[c], arr[c], extra[pos[c]], fr[c], to[c], trip[c], pos[c]}; off[fr[c] + 1]++; }
  for (int j = 0; j < ns; j++) off[j + 1] += off[j];
  #pragma omp parallel
  {
    Entry *E = malloc((size_t)(n + 1) * sizeof(Entry)); int *cnt = malloc(ns*4), *dec = malloc((size_t)n*4); Trip *R = malloc((size_t)ntrip * sizeof(Trip)); float *in = calloc(n, 4), *on = calloc(ntrip, 4);
    float *B = doload ? calloc(npos,4) : 0, *L = doload ? calloc(npos,4) : 0, *F = doload ? calloc(npos,4) : 0; double *C = calloc(ns,8), un = 0, tt[6] = {0};
    #pragma omp for schedule(dynamic,1)
    for (int d = 0; d < ns; d++) {
      if (!skim) { int any = 0; for (int o = 0; o < ns && !any; o++) for (int q = 0; q < nm; q++) any |= Q[((long)q*ns+o)*ns+d] > 0; if (!any) continue; }
      memset(cnt, 0, ns*4); for (int t = 0; t < ntrip; t++) R[t].cost = INF;
      for (int c = n - 1; c >= 0; c--) {
        const Con *x = S + c; Trip *r = R + x->trip; int g = x->to; Trip b = *r; int w = STAY;                           /* stay on the train */
        if (g == d) { if (x->arr < b.cost + .001f) { b = (Trip){x->arr, x->arr, 0, 0}; w = ARRIVE; } }
        else {
          const Entry *e = next_train(E + off[g], E + off[g] + cnt[g], x->arr + change[g]);                                     /* change here */
          if (e && e->cost + penalty < b.cost - .001f) { b = (Trip){e->cost + penalty, x->arr + change[g] + e->end - e->dep, e->ex, e->n + 1}; w = e->con; }
        }
        for (int l = 0; l < nlink; l++) if (la[l] == g) {                                                                    /* walk to the station next door */
          if (lb[l] == d) { if (x->arr + lt[l] < b.cost - .001f) { b = (Trip){x->arr + lt[l], x->arr + lt[l], 0, 0}; w = ARRIVE; } }
          else { const Entry *e = next_train(E + off[lb[l]], E + off[lb[l]] + cnt[lb[l]], x->arr + lt[l]); if (e && e->cost + penalty < b.cost - .001f) { b = (Trip){e->cost + penalty, x->arr + lt[l] + e->end - e->dep, e->ex, e->n + 1}; w = e->con; } }
        }
        if (b.cost >= INF) continue;
        b.cost += x->ex; b.ex += x->ex; *r = b; dec[c] = w; int f = x->fr; if (f == d) continue;
        Entry *top = E + off[f] + cnt[f]; if (cnt[f] && b.cost >= top[-1].cost - .001f) continue;                            /* a later train is as good */
        if (cnt[f] && top[-1].dep <= x->dep) { top--; cnt[f]--; }
        *top = (Entry){x->dep, b.cost, b.end, b.ex, b.n, c}; cnt[f]++;
      }
      int cmin = n;
      for (int o = 0; o < ns; o++) {
        if (o == d) continue;
        double qs = 0; if (doload) for (int q = 0; q < nm; q++) qs += Q[((long)q*ns+o)*ns+d]; if (!skim && qs <= 0) continue;
        float direct = INF; const Entry *lo[8], *p[8]; float add[8]; int m = 0; lo[0] = E + off[o]; p[0] = lo[0] + cnt[o] - 1; add[0] = 0; m = 1;
        for (int l = 0; l < nlink; l++) if (la[l] == o) { if (lb[l] == d) direct = lt[l]; else if (m < 8) { lo[m] = E + off[lb[l]]; p[m] = lo[m] + cnt[lb[l]] - 1; add[m++] = lt[l]; } }
        double sT[4] = {0}, sR[4] = {0}, sW[4] = {0}, sN[4] = {0}, sX[4] = {0}; long od = (long)o*ns + d;
        for (int k = 0; k < nt; k++) {
          double f = 0; if (qs > 0) for (int q = 0; q < nm; q++) f += pf[(long)q*nt+k] * Q[((long)q*ns+o)*ns+d];
          float any = 0; for (int q = 0; q < nk; q++) any += skimw[q*nt+k]; if (f <= 0 && !(any > 0)) continue;
          double u = o * .37 + k * .6180339887; u -= (long)u;                                        /* spread over the step by the golden ratio, so that a wait does not depend on how the steps and the trains line up */
          float s = t0[k] + (float)u * step, best = direct < INF ? s + direct : INF; int bi = -1;
          for (int i = 0; i < m; i++) { while (p[i] >= lo[i] && p[i]->dep < s + add[i]) p[i]--; if (p[i] >= lo[i] && p[i]->cost < best - .001f) { best = p[i]->cost; bi = i; } }
          if (best >= INF || best - s > 300) { un += f; continue; }
          float tm = direct, wt = 0, rid = direct, xt = 0; int nc = 0;
          if (bi >= 0) { const Entry *e = p[bi]; nc = e->n; wt = e->dep - add[bi] - s; if (wt > cap_wait) wt = cap_wait; xt = e->ex; tm = e->cost - penalty * nc - xt - e->dep + add[bi] + wt; rid = e->end - e->dep + add[bi]; if (f > 0) { in[e->con] += f; F[S[e->con].pos] += f; if (e->con < cmin) cmin = e->con; } }
          for (int q = 0; q < nk; q++) if (skimw[q*nt+k] > 0) { double w = skimw[q*nt+k]; sT[q] += w * tm; sR[q] += w * rid; sW[q] += w; sN[q] += w * nc; sX[q] += w * xt; }
          if (f > 0) { tt[0] += f; tt[1] += f * tm; tt[2] += f * wt; tt[3] += f * rid; if (bi >= 0) { tt[4] += f * nc; tt[5] += f * (nc + 1); } }
        }
        for (int q = 0; q < nk; q++) { long z = (long)q*ns*ns + od; T[z] += sT[q]; RIDE[z] += sR[q]; WT[z] += sW[q]; NCH[z] += sN[q]; XT[z] += sX[q]; }
      }
      if (cmin < n) {
        for (int c = cmin; c < n; c++) {
          const Con *x = S + c; float a = in[c], v = on[x->trip] + a; if (v <= 0) continue;
          B[x->pos] += a; in[c] = 0; if (dec[c] == STAY) { on[x->trip] = v; continue; }
          L[x->pos] += v; on[x->trip] = 0; if (dec[c] >= 0) { in[dec[c]] += v; C[S[dec[c]].fr] += v; }
        }
      }
    }
    #pragma omp critical
    { if (doload) for (int i = 0; i < npos; i++) { board[i] += B[i]; alight[i] += L[i]; first[i] += F[i]; } for (int i = 0; i < ns; i++) chg[i] += C[i]; *unserved += un; for (int i = 0; i < 6; i++) tot[i] += tt[i]; }
    free(E); free(cnt); free(dec); free(R); free(in); free(on); free(B); free(L); free(F); free(C);
  }
  free(S); free(off);
}
