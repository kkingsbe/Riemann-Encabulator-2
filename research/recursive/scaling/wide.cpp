// Extend the original VM in a separate translation unit. Reuse its exact
// instruction, population and random tape semantics, including all ties.
#include "../discovery/machine.cpp"
extern "C" {
#include "../codes/scan.c"
}

namespace {
// Each of the 256 eight-bit input words contributes one bit. The four
// 64-bit lanes correspond to the leading two bits of that input.
struct Six {
    U image[8][256][4]{};
    U left[2][256]{}, center[4][256]{};

    explicit Six(unsigned r) {
        for (unsigned x=0; x<256; ++x) {
            unsigned y=0;
            for (int j=0;j<6;++j) y|=((r>>((x>>j)&7))&1)<<j;
            image[y/8][1<<(y%8)][x/64] |= U(1)<<(x%64);
        }
        for (int x=0;x<64;++x) {
            left[x/32][1<<((x/4)%8)] |= U(1)<<x;
            center[x/16][1<<((x/2)%8)] |= U(1)<<x;
        }
        for (int v=1;v<256;++v) {
            const int lo=v&-v, rest=v-lo;
            for (auto &chunk:image)
                for (int i=0;i<4;++i) chunk[v][i]=chunk[lo][i]|chunk[rest][i];
            for (auto &part:left) part[v]=part[lo]|part[rest];
            for (auto &part:center) part[v]=part[lo]|part[rest];
        }
    }

    int value(unsigned s,U word) const {
        const U f=word<<1; // normalized zero entry
        U out[4]{}, seen[8]{};
        U a[4]{}, b[2]{};
        for (int j=0;j<8;++j) {
            unsigned byte=(f>>(8*j))&255;
            for (int i=0;i<4;++i) out[i]|=image[j][byte][i];
            a[j/2]|=left[j%2][byte];
            b[j/4]|=center[j%4][byte];
        }
        int residual=0;
        for (int i=0;i<4;++i) {
            U target=0;
            for (int t=0;t<8;++t) {
                const U hit=(t&4?a[i]:~a[i]) & (t&2?b[i%2]:~b[i%2]) & (t&1?f:~f);
                seen[t]|=hit;
                if ((s>>t)&1) target|=hit;
            }
            residual+=__builtin_popcountll(out[i]^target);
        }
        int missing=!((f^(f>>1))&0x5555555555555555ULL);
        missing+=!((f^(f>>32))&0xffffffffULL);
        for (U h:seen) missing+=h==0;
        return residual+16*missing;
    }
};

const Six& six(unsigned r) {
    static std::unique_ptr<Six> bank[256];
    if (!bank[r]) bank[r]=std::make_unique<Six>(r);
    return *bank[r];
}
}

extern "C" int loss6(unsigned r,unsigned s,U word) {
    return six(r).value(s,word);
}

// Input rows have already passed the Python bounds check. No early stopping.
extern "C" void evaluate6(const U *codes,int count,const U *rows,int tasks,U *out) {
    for (int i=0;i<tasks;++i) {
        const U *row=rows+i*5;
        const auto &eq=six(row[1]);
        const unsigned s=row[2], n=row[4];
        Rng rng{row[3]};
        Population start;
        for (int j=0;j<4;++j) {
            U v=rng.draw() & (~U(0)>>1);
            start.add(v,eq.value(s,v));
        }
        std::vector<Move> tape;
        tape.reserve(n-4);
        for (unsigned t=4;t<n;++t) tape.emplace_back(rng);
        for (int p=0;p<count;++p) {
            Population pop=start;
            unsigned age=0, first=pop.loss[0]==0 ? 4 : 0;
            for (unsigned t=4;t<n;++t) {
                U v=execute(codes[p],pop.words,63,age,t-4,n-4,tape[t-4]);
                age=pop.add(v,eq.value(s,v)) ? 0 : age+1;
                if (!first && pop.loss[0]==0) first=t+1;
            }
            U *dst=out+3*(p*tasks+i);
            dst[0]=pop.loss[0]; dst[1]=pop.words[0]; dst[2]=first;
        }
    }
}
