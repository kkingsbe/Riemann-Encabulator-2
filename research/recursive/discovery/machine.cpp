// A fixed interpreter. The same eight-byte program proposes edits of 15- or
// 31-bit recodings, graph cuts and the 64-bit search programs themselves.
#include <algorithm>
#include <array>
#include <cstdint>
#include <memory>
#include <unordered_map>
#include <vector>
using U = uint64_t;
using Wide = __uint128_t;

namespace {
U mix(U z) {
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}
struct Rng {
    U state;
    U draw(){ return mix(state+=0x9e3779b97f4a7c15ULL); }
};
struct Move {
    U coin, noise, operand, slice;
    explicit Move(Rng& rng):coin(rng.draw()),noise(rng.draw()),operand(rng.draw()),slice(rng.draw()){}
};

// Start at the best available candidate. Each byte specifies a guard, an
// operand and an operation on the accumulator. No access to inputs or answers.
U execute(U code, const U *pop, unsigned n, unsigned age, unsigned step,
          unsigned horizon, const Move& m) {
    const U mask=n==64 ? ~U(0) : (U(1)<<n)-1;
    U v=pop[0], rnd=m.noise, operand=m.operand;
    for (unsigned j=0;j<8;++j,code>>=8) {
        const unsigned inst=code&255;
        const unsigned coin=(m.coin>>(8*j))&255;
        bool active=false;
        switch(inst>>5) {
            case 0: active=true; break;
            case 1: active=coin<128; break;
            case 2: active=coin<64; break;
            case 3: active=coin<32; break;
            case 4: active=age>=8; break;
            case 5: active=age<4; break;
            case 6: active=2*step>=horizon; break;
            default: break;
        }
        // Every instruction has a predetermined random tape, even when skipped.
        rnd=mix(rnd+j); operand=mix(operand+j);
        if (!active) continue;
        U w;
        switch ((inst>>3)&3) {
            case 0: w=pop[0]; break;
            case 1: w=pop[1+((operand>>32)%3)]; break;
            case 2: w=pop[(operand>>32)&3]; break;
            default: w=operand&mask; break;
        }
        switch (inst&7) {
            case 0: v^=U(1)<<(rnd%n); break;
            case 1: v^=rnd & m.slice & mix(rnd); break;
            case 2: v=w; break;
            case 3: v=(v & rnd)|(w & ~rnd); break;
            case 4: v&=w; break;
            case 5: v|=w; break;
            case 6: v^=w; break;
            case 7: { U cut=(U(1)<<(rnd%n))-1; v=(v & cut)|(w & ~cut); break; }
        }
        v&=mask;
    }
    return v;
}

struct Population {
    U words[4]={};
    int loss[4]={100000000,100000000,100000000,100000000};
    int size=0;
    bool add(U word, int cost) {
        if (size==4 && cost>=loss[3]) return false;
        for(int i=0;i<size;i++) if(words[i]==word) return false;
        int p=std::min(size,3);
        while(p>0 && cost<loss[p-1]) {
            loss[p]=loss[p-1]; words[p]=words[p-1]; --p;
        }
        bool gain=cost<loss[0];
        words[p]=word;loss[p]=cost;size=std::min(4,size+1);
        for (int i=size;i<4;i++) words[i]=words[0];
        return gain;
    }
};

int weight(Wide v) {
    return __builtin_popcountll(U(v))+__builtin_popcountll(U(v>>64));
}
// Precompute how table bits fan out to all local input words.
// Neither the program nor the meta-optimizer can inspect these tables.
struct Equation {
    Wide refs[4][4][256]{};
    Wide mask;
    int k,m,s;
    std::vector<uint8_t> cache;
    Equation(int width,int r,int target):k(width),m(1<<k),s(target) {
        mask=k==4 ? Wide(~U(0)) : ~Wide(0);
        if(k==4) cache.assign(32768,255);
        for(int x=0;x<4*m;x++) {
            int y=0;
            for(int j=0;j<k;j++) y|=((r>>((x>>j)&7))&1)<<j;
            const int arg[4]={x>>2,(x>>1)%m,x%m,y};
            for(int i=0;i<4;i++)
                refs[i][arg[i]>>3][1<<(arg[i]&7)] |= Wide(1)<<x;
        }
        for(auto& dim:refs) for(auto& q:dim) for(int v=1;v<256;++v)
            q[v]=q[v&(v-1)]|q[v&-v];
    }
    int value(U genome) {
        if(k==4 && cache[genome]!=255) return cache[genome];
        const U f=genome<<1;
        Wide v[4]{};
        for(int i=0;i<4;i++) {
            const auto &a=refs[i];
            v[i]=a[0][f&255]|a[1][(f>>8)&255];
            if(k==5) v[i]|=a[2][(f>>16)&255]|a[3][f>>24];
        }
        const Wide bits[3][2]={{mask^v[0],v[0]},{mask^v[1],v[1]},{mask^v[2],v[2]}};
        int missing=0;
        Wide target=0;
        for(int t=0;t<8;t++) {
            Wide hit=bits[0][t>>2]&bits[1][(t>>1)&1]&bits[2][t&1];
            missing+=hit==0;
            if((s>>t)&1) target|=hit;
        }
        missing+=!((f^(f>>1))&0x55555555);
        missing+=!((f^(f>>(m/2)))&((U(1)<<(m/2))-1));
        const int cost=weight(target^v[3])+(m/4)*missing;
        if(k==4) cache[genome]=uint8_t(cost);
        return cost;
    }
};
Equation& equation(int k,int r,int s) {
    static std::unordered_map<int,std::unique_ptr<Equation>> bank;
    int q=(k<<16)|(r<<8)|s;
    auto& eq=bank[q];
    if(!eq) eq=std::make_unique<Equation>(k,r,s);
    return *eq;
}
}

extern "C" void generate(U editor,const U *pool,U seed,int count,int max_age,U *out) {
    Rng rng{seed};
    for(int j=0;j<count;j++) {
        Move tape(rng);
        out[j]=execute(editor,pool,64,max_age+j,j,count,tape);
    }
}

extern "C" int defect(int k,int r,int s,U genome) {
    return equation(k,r,s).value(genome);
}

// Each row is [k,r,s,seed,trials]. For graph tasks k=0, r indexes a
// privately computed oracle of exact cut deficits. No early stopping.
extern "C" void evaluate(const U *programs,int count,const U *rows,int tasks,
                         const uint16_t *graphs,U *out) {
    for(int i=0;i<tasks;i++) {
        auto *row=rows+i*5;
        int k=row[0],r=row[1],s=row[2],trials=row[4];
        Equation *eq=k ? &equation(k,r,s) : nullptr;
        const unsigned n=k==5 ? 31 : 15;
        Rng rng{row[3]};
        Population start;
        const auto score=[&](U w) {return k ? eq->value(w) : int(graphs[r*32768+w]);};
        for(int t=0;t<4;t++) {
            U v=rng.draw()&((U(1)<<n)-1);
            start.add(v,score(v));
        }
        std::vector<Move> tape;
        tape.reserve(trials-4);
        for(int t=4;t<trials;t++) tape.emplace_back(rng);
        for(int p=0;p<count;p++) {
            Population pop=start;
            int age=0,first=pop.loss[0]==0 ? 4 : 0;
            for(int t=4;t<trials;t++) {
                U v=execute(programs[p],pop.words,n,age,t-4,trials-4,tape[t-4]);
                age=pop.add(v,score(v)) ? 0 : age+1;
                if(!first && pop.loss[0]==0) first=t+1;
            }
            U *dst=out+3*(p*tasks+i);
            dst[0]=pop.loss[0]; dst[1]=pop.words[0]; dst[2]=first;
        }
    }
}
