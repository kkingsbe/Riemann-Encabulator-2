/* Exhaustive local checks. y[r, x] is the new central k-block of a (k+2)-word.
   One call scores n independent truth tables, one byte per entry. */
#include <stdint.h>

void scan(int k, int n, int nr, const uint8_t *rules, const uint8_t *y,
          const uint8_t *reps, const uint8_t *trivial, const uint8_t *tables,
          int16_t *result) {
    const int m = 1 << k;
    for (int i=0; i<n; ++i) {
        const uint8_t *t = tables + i*m;
        int group[512], counts[8]={0}, order[512], pos[8]={0};
        int16_t *row = result + i*nr;
        for (int x=0; x<4*m; ++x) {
            int v = 4*t[x>>2]+2*t[(x>>1)%m]+t[x%m];
            group[x]=v;
            ++counts[v];
        }
        int full=1;
        for (int v=0; v<8; ++v) {
            if (!counts[v]) full=0;
            if (v) pos[v]=pos[v-1]+counts[v-1];
        }
        if (!full) {
            for (int j=0; j<nr; ++j) row[j]=-2;
            continue;
        }
        /* Contiguous groups allow early rejection on the first conflict. */
        for (int x=0; x<4*m; ++x) order[pos[group[x]]++]=x;
        for (int j=0; j<nr; ++j) {
            const uint8_t *out = y + (rules[j]*4*m);
            int s=0, lo=0;
            for (int v=0; v<8; ++v) {
                int bit=t[out[order[lo]]];
                s |= bit << v;
                for (int z=lo+1; z<pos[v]; ++z) {
                    if (t[out[order[z]]]!=bit) { s=-1; break; }
                }
                if (s<0) break;
                lo=pos[v];
            }
            if (s>=0 && (trivial[s] || reps[s]==reps[rules[j]])) s=-1;
            row[j]=(int16_t)s;
        }
    }
}
