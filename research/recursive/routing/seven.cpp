// Retain the exact 6-bit expert and extend its three active instructions to
// 127 mutable bits. The two 64-bit halves share a crossover partner.
#include "../scaling/wide.cpp"

namespace {
struct Seven {
    U images[16][256][8]{};
    U twice[4][256]{}, four[2][256]{};

    explicit Seven(unsigned r) {
        for (int x=0; x<512; ++x) {
            int y=0;
            for (int j=0;j<7;++j) y |= ((r>>((x>>j)&7))&1)<<j;
            images[y/8][1<<(y%8)][x/64] |= U(1)<<(x%64);
        }
        for (int x=0;x<64;++x) {
            twice[x/16][1<<((x/2)%8)] |= U(1)<<x;
            four[x/32][1<<((x/4)%8)] |= U(1)<<x;
        }
        for (int v=1;v<256;++v) {
            const int b=v&-v, rest=v-b;
            for (auto &p:images)
                for (int i=0;i<8;++i) p[v][i]=p[b][i]|p[rest][i];
            for (auto &p:twice) p[v]=p[b]|p[rest];
            for (auto &p:four) p[v]=p[b]|p[rest];
        }
    }
    int value(int s, Wide f) const {
        U left[8]{}, center[4]{}, seen[8]{}, updated[8]{};
        for (int j=0;j<16;++j) {
            int v=int(f>>(8*j))&255;
            for (int i=0;i<8;++i) updated[i] |= images[j][v][i];
            left[j/2] |= four[j%2][v];
            center[j/4] |= twice[j%4][v];
        }
        int loss=0;
        for (int i=0;i<8;++i) {
            U target=0, a=left[i], b=center[i%4], c=U(f>>(64*(i%2)));
            for (int t=0;t<8;++t) {
                U group=(t&4?a:~a)&(t&2?b:~b)&(t&1?c:~c);
                seen[t] |= group;
                if ((s>>t)&1) target |= group;
            }
            loss+=__builtin_popcountll(updated[i]^target);
        }
        int missing=!( (f^(f>>1)) & (~Wide(0)/3) );
        missing+=U(f)==U(f>>64);
        for (auto m:seen) missing+=m==0;
        return loss+32*missing;
    }
};

const Seven& seven(int r) {
    static std::unique_ptr<Seven> cache[256];
    if (!cache[r]) cache[r]=std::make_unique<Seven>(r);
    return *cache[r];
}

Wide pairword(U low,U high) {return (Wide(high)<<64)|low;}
}

extern "C" void defects(int k,int r,int s,const U *tables,int n,int *out) {
    for (int i=0;i<n;++i) {
        Wide f=pairword(tables[i*2], tables[i*2+1]);
        out[i]=k==6 ? six(r).value(s,U(f)>>1) : seven(r).value(s,f);
    }
}

extern "C" void expert7(const U *rows,int n,U *out) {
    for (int i=0;i<n;++i) {
        const U *row=rows+5*i;
        auto &eq=seven(row[1]);
        Rng rng{row[3]};
        Wide pop[4]{};
        int cost[4]={9999,9999,9999,9999}, size=0;
        int first=0;
        for (int t=0;t<512;++t) {
            Wide v;
            if (t<4) {
                U lo=rng.draw(), hi=rng.draw();
                v=pairword(lo,hi>>1);
            } else {
                Move m(rng);
                U noise=mix(m.noise), q=mix(m.operand);
                Wide mask=pairword(noise, mix(m.slice));
                v=(pop[0]&mask) | (pop[1+(q>>32)%3]&~mask);
                noise=mix(noise+1);
                v^=Wide(1)<<(noise%127);
                if (((m.coin>>16)&255)<64) v^=Wide(1)<<(mix(noise+2)%127);
            }
            int e=eq.value(row[2],v<<1);
            if (size==4 && e>=cost[3]) continue;
            bool duplicate=false;
            for (int j=0;j<size;++j) duplicate|=pop[j]==v;
            if (duplicate) continue;
            int j=std::min(size,3);
            while(j>0 && e<cost[j-1]) {
                pop[j]=pop[j-1]; cost[j]=cost[j-1]; --j;
            }
            pop[j]=v; cost[j]=e;
            size=std::min(4,size+1);
            for (int l=size;l<4;++l) pop[l]=pop[0];
            if (!first && !cost[0]) first=std::max(4,t+1);
        }
        out[4*i]=cost[0]; out[4*i+1]=U(pop[0]); out[4*i+2]=U(pop[0]>>64); out[4*i+3]=first;
    }
}
