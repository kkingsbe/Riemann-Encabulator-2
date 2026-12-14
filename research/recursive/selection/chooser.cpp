// Study 8G. Keep the exact verifier, meter and proof semantics of 8F.
#include "../economy/engine.cpp"

namespace selection {
constexpr int K=6;
using Menu=std::array<Code,K>;
enum Arm {Learn, Block, Direct, Order, Hand, Compact, Size, GroupHand, GroupCompact};

// Symmetrize one learned endpoint cut. Apply the highest ranked output
// mask at every offset to every triple, retaining gaps in the projection.
Menu menu(int end,int slide) {
    Menu m;
    m[1]={describe(10,15)};
    m[2]={describe(8,15),describe(9,15),describe(10,31)};
    if (end) m[3]={describe(8,end),describe(9,end)};
    if (slide) m[4]={describe(10,slide)};
    if (end && slide) m[5]={describe(8,end),describe(9,end),describe(10,slide)};
    for (int j=3;j<K;++j)
        for (int i=1;i<j;++i)
            if (m[i]==m[j]) m[j].clear();
    return m;
}

int context(const Row &a) {
    int ones=__builtin_popcountll(a.f), n=1<<a.p;
    return 4*std::min(ones,n-ones)<=n;
}

// Export the ranked discovery, measured work and a two-stratum estimator.
// Only development rows may enter this call.
API void calibrate(const Row* train,int count,const Row* dev,int n,U* out) {
    Time start=Clock::now();
    Engine e;
    Code raw=discover(e,train,count);
    out[0]=e.work;
    out[1]=raw.size();
    int end=0,slide=0;
    for (int j=0;j<int(raw.size());++j) {
        int op=raw[j], mask=op&255;
        out[2+j]=op;
        ++e.work;
        if ((op>>10)>=8) {
            if (!end) end=mask;
        } else if (!slide) {
            slide=mask>>__builtin_ctz(unsigned(mask));
        }
    }
    Menu choices=menu(end,slide);
    out[8]=end; out[9]=slide;
    // One shared cache across options on tuning examples only.
    Engine tune;
    for (int i=0;i<n;++i) {
        const Row &a=dev[i];
        U* bin=out+10+context(a)*K;
        tune.work+=2;
        ++bin[0];
        U saved=0;
        for (int j=1;j<K;++j) {
            ++tune.work;
            if (tune.screen(a,choices[j])) {
                if (!saved) {
                    U before=tune.work;
                    if (tune.direct(a)<=0) {out[35]=1; return;}
                    saved=tune.work-before;
                }
                ++tune.work;
                bin[j]+=saved;
            }
        }
    }
    // Shrink each stratum by four examples at the overall mean. Integer
    // arithmetic keeps ties and deployment reproducible across compilers.
    for (int b=0;b<2;++b) {
        U* bin=out+10+b*K;
        for (int j=1;j<K;++j) {
            tune.work+=5;
            out[22+b*K+j]=(n*bin[j]+4*(out[10+j]+out[10+K+j]))/(n*(bin[0]+4));
        }
    }
    out[34]=e.work+tune.work;
    out[36]=elapsed(start);
}

// Forecast compilation once per shared A, once per distinct B. Windows
// are shared by the two endpoint instructions. Charge an upper bound for
// support writes and intersections. A successful candidate can end early.
U forecast(Engine &e,const Code &code,const Row* rows,const int* idx,int count) {
    const Row &a=rows[*idx];
    int p=int(a.p),q=int(a.q);
    U cost=0;
    int spans=0,types=0;
    for (int op:code) {
        int ev=op>>10,mask=op&255,d=width(mask);
        bool ends=ev!=10;
        int n=ends ? q : q+2;
        ++e.work;
        cost+=count;
        if (d>n) continue;
        int words=1<<n, windows=1<<(p+d-1);
        ++e.work;
        if (!e.allowed.count({a.f,a.p,a.q,U(ev*256+mask)})) {
            if (!(spans&(1<<d))) {
                ++e.work;
                if (!e.windows.count({a.p,a.f,U(d),0})) cost+=(d+1)*windows;
                spans|=1<<d;
            }
            cost+=1+(1<<d)+(ends ? 3 : 2)*windows+(ends ? 2 : n-d+2)*words;
        }
        if (!(types&(1<<ends))) {
            for (int i=0;i<count;++i) {
                e.work+=2;
                if (!e.required.count({rows[idx[i]].g,a.q,U(ends),0}))
                    cost+=ends ? 5*words : 4*words;
            }
            types|=1<<ends;
        }
        cost+=count*(2+(ends ? 1 : 8)*((words+63)/64));
    }
    return cost;
}

int choose(Engine &e,const Menu &choices,const U* model,const Row* rows,
           const int* idx,int count,int arm) {
    if (arm==Hand || arm==GroupHand) return 1;
    if (arm==Compact || arm==GroupCompact) return 2;
    if (arm==Order || arm==Direct) return 0;
    const Row &a=rows[*idx];
    int k=int(a.p+a.q)-1;
    if (arm==Size) {
        e.work+=2;
        if (count==1) return 0;
        return k>=10 || count>=4 ? 2 : 1;
    }
    ++e.work;
    const U* values=model+22+context(a)*K;
    U best=0;
    int action=0;
    for (int j=1;j<K;++j) {
        e.work+=2;
        if (!values[j] || choices[j].empty()) continue;
        U gross=(values[j]*count)<<(k-8);
        U cost=forecast(e,choices[j],rows,idx,count);
        // The intervention pays the same estimation cost before masking.
        if (arm==Block && j>=3) continue;
        if (gross>cost+best) {best=gross-cost; action=j;}
    }
    return action;
}

// Stable grouping by first premise within each statement. All output logs
// are in visit order. Stats and the clock continue across the two sweeps.
API void search_groups(const Row* rows,const int* offsets,int n,int arm,
                       const U* model,int* log,U* stats) {
    Time start=Clock::now();
    Engine e;
    Menu choices=menu(int(model[8]),int(model[9]));
    U planning=0,groups=0;
    bool reorder=arm!=Direct && arm!=Hand && arm!=Compact;
    for (int h=0;h<n;++h) {
        int begin=offsets[h],end=offsets[h+1],pos=begin;
        unsigned taken=0;
        for (int j=begin;j<end;++j) {
            if (taken&(1u<<(j-begin))) continue;
            U before=e.work;
            int indices[16]={j},count=1;
            if (reorder) {
                ++e.work;
                for (int u=j+1;u<end;++u) {
                    if (taken&(1u<<(u-begin))) continue;
                    e.work+=2;
                    if (rows[j].f==rows[u].f && rows[j].p==rows[u].p) {
                        taken|=1u<<(u-begin);
                        indices[count++]=u;
                        ++e.work;
                    }
                }
            }
            int action=choose(e,choices,model,rows,indices,count,arm);
            planning+=e.work-before;
            ++groups;
            bool done=false;
            for (int i=0;i<count;++i) {
                const Row &a=rows[indices[i]];
                int result=e.screen(a,choices[action]);
                if (!result) {
                    result=-e.direct(a);
                    if (result>0) {log[pos]=-1; return;}
                    done=result==0;
                }
                log[pos++]=action*16384+1024+result;
                if (done) break;
            }
            if (done) break;
        }
        U* s=stats+7*h;
        s[0]=e.work; s[1]=e.built; s[2]=e.tried; s[3]=e.compiled;
        s[4]=planning; s[5]=groups; s[6]=elapsed(start);
    }
}
} // namespace selection
