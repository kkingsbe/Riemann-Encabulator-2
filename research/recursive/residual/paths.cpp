// Study 8H. Keep the original meter, compact screen and final verifier.
#include "../economy/engine.cpp"

namespace residual {
const Code compact={describe(8,15),describe(9,15),describe(10,31)};
constexpr int families[4][4]={{8,9,-1,-1},{0,7,-1,-1},{2,5,-1,-1},{1,3,4,6}};
enum Arm {Learned, Removed, Unguarded, Compact, Bounded, Complete, Wide};

// Frontier bit i denotes a possible p-1 symbol overlap. After reading the
// next output, merge adjacent pairs and squeeze the even bits to the right.
static U squeeze(U v) {
    v=(v|(v>>1))&0x5555555555555555ULL;
    v=(v|(v>>1))&0x3333333333333333ULL;
    v=(v|(v>>2))&0x0f0f0f0f0f0f0f0fULL;
    v=(v|(v>>4))&0x00ff00ff00ff00ffULL;
    v=(v|(v>>8))&0x0000ffff0000ffffULL;
    return (v|(v>>16))&0xffffffffULL;
}

static bool path(Engine &e,const Row &a,int event,int word) {
    int half=1<<(a.p-1), n=int(a.q)+(event<8 ? 2 : 0);
    U active=(U(1)<<half)-1;
    for (int j=0;j<n;++j) {
        U edges=(word>>j)&1 ? a.f : ~a.f;
        // The external flip touches just one boundary window.
        if (event==8 && j==0) {
            U delta=(a.f^(a.f>>1))&0x5555555555555555ULL;
            edges&=delta|(delta<<1);
            e.work+=3;
        }
        if (event==9 && j==n-1) {
            U delta=a.f^(a.f>>half);
            edges&=delta|(delta<<half);
            e.work+=3;
        }
        U possible=(active|(active<<half))&edges;
        e.work+=2;
        if (!possible) return false;
        if (j+1<n) {
            active=squeeze(possible);
            e.work+=6;
        }
    }
    return true;
}

struct Receipt {
    U count=0, guard=0, total=0, rejected=0;
};

// Inspect only words not already eliminated by compact. Both members of an
// endpoint flip pair are equally reachable, so use a canonical representative.
static Receipt inspect(Engine &e,const Row &a,int event,U limit) {
    U before=e.work;
    bool end=event>=8;
    const auto &possible=e.possible(a,end ? event : 10,end ? 15 : 31);
    const auto &needed=e.obligations(a,end)[event%8];
    Bits live{};
    int chunks=((1<<(int(a.q)+(end ? 0 : 2)))+63)/64;
    Receipt rec;
    for (int j=0;j<chunks;++j) {
        U z=possible[j]&needed[j];
        if (event==8) z&=0x5555555555555555ULL;
        if (event==9) z&=(U(1)<<(1<<(a.q-1)))-1;
        e.work+=3+end;
        live[j]=z;
        rec.count+=__builtin_popcountll(z);
    }
    ++e.work;
    rec.guard=e.work-before;
    if (rec.count<=limit) {
        rec.rejected=1;
        for (int j=0;j<chunks && rec.rejected;++j) {
            for (U z=live[j];z;z&=z-1) {
                e.work+=2;
                if (path(e,a,event,64*j+__builtin_ctzll(z))) {
                    rec.rejected=0;
                    break;
                }
            }
        }
    }
    rec.total=e.work-before;
    return rec;
}

struct Example {
    U direct=0;
    U weight=1;
    Receipt events[10];
    bool active=true;
};

static bool predict(const Example& x,int family,U limit,U &charge) {
    charge=1;
    for (int event:families[family]) {
        if (event<0) break;
        const Receipt& r=x.events[event];
        if (r.count>limit) charge+=r.guard;
        else {
            charge+=r.total;
            if (r.rejected) return true;
        }
    }
    return false;
}

// Fit an ordered list of proof obligations and branch limits from failures.
// All calibration runs are charged, including direct positive verification.
API void develop(const Row* rows,int n,const int* prior,int archive,U* model,U* evidence) {
    Time start=Clock::now();
    Engine e;
    std::vector<Example> survivors;
    std::array<std::map<int,int>,4> alternatives;
    int seen[2]={}, kept[2]={};
    Code selected;
    for (int i=0;i<n;++i) {
        if (!archive) {selected.push_back(i); continue;}
        e.work+=2;
        if (prior[i]>0) continue;
        int failed=prior[i]<0;
        ++seen[failed];
        e.work+=2;
        if (kept[failed]<(failed ? 3 : 1)) {
            ++kept[failed];
            selected.push_back(i);
            e.work+=2;
        }
    }
    for (int i:selected) {
        const Row& a=rows[i];
        U* log=evidence+42*i;
        int excluded=e.screen(a,compact);
        if (archive && excluded) {model[18]=1; return;}
        if (excluded) {log[0]=excluded; continue;}
        Example x;
        U before=e.work;
        int loss=e.direct(a);
        if (loss<0) {model[18]=1; return;}
        if (archive) {
            if (loss!=-prior[i]) {model[18]=1; return;}
            x.weight=U(seen[loss!=0])*std::max(1,kept[loss==0]);
            e.work+=4;
        }
        x.direct=e.work-before;
        log[0]=loss ? 16384+loss : 0;
        log[1]=x.direct;
        bool detected=false;
        for (int f=0;f<4;++f) for (int event:families[f]) {
            if (event<0) break;
            Receipt r=inspect(e,a,event,256);
            x.events[event]=r;
            U* data=log+2+4*event;
            data[0]=r.count; data[1]=r.guard; data[2]=r.total; data[3]=r.rejected;
            e.work+=4;
            if (r.rejected) {
                detected=true;
                ++alternatives[f][int(r.count)];
                ++e.work;
            }
        }
        if (detected!=(loss!=0)) {model[18]=1; return;}
        survivors.push_back(x);
    }
    model[0]=e.work;
    for (int stage=0;stage<4;++stage) {
        int best=-1;
        U limit=0,gain=0;
        for (int f=0;f<4;++f) for (auto option:alternatives[f]) {
            U saved=0, cost=0;
            ++e.work;
            for (const auto& x:survivors) {
                ++e.work;
                if (!x.active) continue;
                U bill=0;
                if (predict(x,f,option.first,bill)) saved+=x.direct*x.weight;
                cost+=bill*x.weight;
                e.work+=f==3 ? 5 : 3;
            }
            if (saved>cost+gain) {best=f; limit=option.first; gain=saved-cost;}
        }
        if (best<0) break;
        ++model[1];
        model[2+3*stage]=best;
        model[3+3*stage]=limit;
        model[4+3*stage]=gain;
        alternatives[best].clear();
        for (auto& x:survivors) {
            U bill=0;
            e.work+=1;
            if (x.active) {
                if (predict(x,best,limit,bill)) x.active=false;
                e.work+=best==3 ? 5 : 3;
            }
        }
    }
    model[14]=e.work;
    model[15]=elapsed(start);
}

API void apply_paths(const Row* rows,const int* offsets,int n,int arm,
                     const U* model,int* log,U* stats) {
    Time start=Clock::now();
    Engine e;
    U probes=0, extra=0;
    for (int j=0;j<n;++j) {
        for (int i=offsets[j];i<offsets[j+1];++i) {
            const auto& a=rows[i];
            int code=0;
            if (arm==Wide) {
                int full=(1<<a.q)-1;
                code=e.screen(a,{describe(8,full),describe(9,full),describe(10,127)});
            } else code=e.screen(a,compact);
            if (!code && arm!=Compact && arm!=Removed && arm!=Wide) {
                U before=e.work;
                bool learned=arm==Learned || arm==Unguarded;
                int steps=learned ? int(model[1]) : 4;
                for (int s=0;s<steps && !code;++s) {
                    ++e.work;
                    int family=learned ? int(model[2+3*s]) : s;
                    U limit=arm==Learned ? model[3+3*s] :
                            arm==Bounded ? (family ? 4 : 2) : 256;
                    for (int event:families[family]) {
                        if (event<0) break;
                        ++probes;
                        if (inspect(e,a,event,limit).rejected) {code=12000+event; break;}
                    }
                }
                extra+=e.work-before;
            }
            if (!code) {
                int loss=e.direct(a);
                if (loss<0) {log[i]=-1; return;}
                if (loss) code=16384+loss;
            }
            log[i]=code;
            if (!code) break;
        }
        U* s=stats+6*j;
        s[0]=e.work; s[1]=e.built; s[2]=probes;
        s[3]=extra; s[4]=e.compiled; s[5]=elapsed(start);
    }
}
} // namespace residual
