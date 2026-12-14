// Study 8F. A fresh, metered engine per deployment. No cached answers across arms.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <map>
#include <vector>

using U = uint64_t;
using Clock = std::chrono::steady_clock;
using Time = Clock::time_point;
U elapsed(Time begin) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-begin).count();
}
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

struct Row {
    U p, f, q, g, r, t;
};
static_assert(sizeof(Row)==6*sizeof(U), "row layout");
using Bits = std::array<U,4>;
using Code = std::vector<int>;
using Bag = std::array<Bits,8>;
using Key = std::array<U,4>;

static int width(unsigned m) {return 32-__builtin_clz(m);}
static int reverse(int x, int d) {
    int z=0;
    for (int j=0;j<d;++j) z=(z<<1)|((x>>j)&1);
    return z;
}
static int describe(int event, int mask, int left=0) {
    return (event<<10)|(left<<8)|mask;
}

struct Engine {
    U work=0, built=0, tried=0, compiled=0;
    std::map<Key,Bits> allowed;
    std::map<Key,Bag> required;
    std::map<Key,std::vector<uint8_t>> windows;
    std::map<std::pair<int,int>,std::vector<int>> updates;

    int read(U f,int x) {++work; return (f>>x)&1;}
    // A neighboring block of d outputs. All maps are oriented low bit first.
    int word(int p,U f,int x,int d) {
        int out=0;
        for (int j=0;j<d;++j) out |= read(f,(x>>j)&((1<<p)-1))<<j;
        return out;
    }
    const std::vector<uint8_t>& outputs(int p,U f,int d) {
        ++work;
        auto &v=windows[{U(p),f,U(d),0}];
        if (v.empty()) {
            int n=1<<(p+d-1);
            v.resize(n);
            for (int x=0;x<n;++x) v[x]=uint8_t(word(p,f,x,d));
            work+=n;
            compiled+=n;
        }
        return v;
    }
    // For an endpoint, require that toggling it changes the first map's
    // boundary output. For an output obligation, test one cut or all offsets.
    const Bits& possible(const Row &a,int kind,int m) {
        const int p=int(a.p), q=int(a.q);
        ++work;
        auto entry=allowed.try_emplace(Key{a.f,a.p,a.q,U(kind*256+m)},Bits{});
        auto &result=entry.first->second;
        if (!entry.second) return result;
        compiled+=sizeof(Bits);
        const bool end=(kind==8 || kind==9);
        int offset=end ? 0 : __builtin_ctz(unsigned(m));
        int mask=m>>offset, d=width(mask);
        const auto &v=outputs(p,a.f,d);
        const int n=int(v.size());
        int flip=kind==8 ? 1 : n/2;
        if (kind==9) mask=reverse(mask,d);
        bool support[256]{};
        work+=1<<d;
        for (int x=0;x<n;++x) {
            ++work;
            if (end) {
                ++work;
                if (v[x]==v[x^flip]) continue;
            }
            ++work;
            support[v[x]&mask]=true;
        }
        int start=kind==9 ? q-d : offset;
        int last=kind==10 ? q+2-d : start;
        for (int w=0;w<(1<<(q+(end ? 0 : 2)));++w) {
            bool ok=true;
            for (int j=start;j<=last;++j) {
                ++work;
                if (!support[(w>>j)&mask]) {ok=false; break;}
            }
            if (ok) {++work; result[w/64]|=U(1)<<(w%64);}
        }
        return result;
    }
    const Bag& obligations(const Row &a,bool ends) {
        ++work;
        auto entry=required.try_emplace(Key{a.g,a.q,U(ends),0},Bag{});
        auto &b=entry.first->second;
        if (!entry.second) return b;
        compiled+=sizeof(Bag);
        const int q=int(a.q);
        if (ends) {
            for (int y=0;y<(1<<q);++y) {
                int value=read(a.g,y);
                for (int side=0;side<2;++side) {
                    if (value!=read(a.g,y^(side ? 1<<(q-1) : 1))) {
                        ++work;
                        b[side][0]|=U(1)<<y;
                    }
                }
            }
        } else {
            for (int w=0;w<(1<<(q+2));++w) {
                int t=word(q,a.g,w,3);
                ++work;
                b[t][w/64]|=U(1)<<(w%64);
            }
        }
        return b;
    }
    // An instruction specifies selected positions and the output obligation.
    // 0..7 test one triple, 8 and 9 test endpoints, 10 is the prior sliding test.
    int screen(const Row& a,const Code& program) {
        const int q=int(a.q);
        for (int op:program) {
            ++work;
            int ev=op>>10, m=op&255;
            bool ends=(ev==8 || ev==9);
            int n=q+(ends ? 0 : 2);
            if (width(m)>n) continue;
            if (op&256) m=reverse(m,n);
            ++tried;
            const auto &ok=possible(a,ends || ev==10 ? ev : 0,m);
            const auto &need=obligations(a,ends);
            for (int t=ev==10 ? 0 : ev;t<=(ev==10 ? 7 : ev);++t) {
                bool overlap=false;
                for (int j=0;j<((1<<n)+63)/64;++j) {
                    ++work;
                    if (ok[j] & need[t%8][j]) {overlap=true; break;}
                }
                if (!overlap) return op;
            }
        }
        return 0;
    }
    // Verify raw candidate tables. Fail fast on inactive ends at deployment.
    int direct(const Row &a,bool all=false) {
        ++built;
        const int p=int(a.p),q=int(a.q),k=p+q-1,n=1<<k;
        uint8_t h[2048];
        for (int x=0;x<n;++x) h[x]=uint8_t(read(a.g,word(p,a.f,x,q)));
        work+=n;
        if (h[0]) return -1;
        int defect=0;
        for (int s=0;s<2;++s) {
            bool changed=false;
            for (int x=0;x<n/2;++x) {
                int l=s ? x : x*2;
                work+=2;
                if (h[l]!=h[l+(s ? n/2 : 1)]) {changed=true; break;}
            }
            if (!changed) {
                defect|=256<<s;
                if (!all) return defect;
            }
        }
        int seen=0;
        for (int w=0;w<4*n && seen!=255;++w) {
            int triple=4*h[w>>2]+2*h[(w>>1)&(n-1)]+h[w&(n-1)];
            work+=3;
            seen|=1<<triple;
        }
        defect|=255-seen;
        if (defect) return defect;
        if (all) return 0;  // Training needs defect labels only. The premises imply the identity.
        ++work;
        auto &images=updates[{int(a.r),k}];
        if (images.empty()) {
            images.resize(4*n);
            for (int w=0;w<4*n;++w) images[w]=word(3,a.r,w,k);
            work+=4*n;
            compiled+=images.size()*sizeof(int);
        }
        for (int w=0;w<4*n;++w) {
            int triple=4*h[w>>2]+2*h[(w>>1)&(n-1)]+h[w&(n-1)];
            work+=5;
            if (h[images[w]]!=read(a.t,triple)) return -1;
        }
        return 0;
    }
};

// Generate a separating projection from two relations, using only observed
// collisions. Removing coordinates afterwards makes each returned cut minimal
// under inclusion. No particular missing word or set of retained bits is given.
static int separate(Engine &e,const Code &left,const Code &right,int n,bool high) {
    auto conflict=[&](int mask) {
        int known[256];
        std::fill_n(known,1<<n,-1);
        e.work+=1<<n;
        for (int w:left) {e.work+=2; known[w&mask]=w;}
        for (int w:right) {
            e.work+=2;
            int x=known[w&mask];
            if (x>=0) return x^w;
        }
        return 0;
    };
    int mask=0;
    while (int difference=conflict(mask)) {
        mask|=high ? 1<<(width(difference)-1) : difference&-difference;
    }
    for (int j=0;j<n;++j) {
        int bit=1<<j;
        if ((mask&bit) && !conflict(mask^bit)) mask^=bit;
    }
    return mask;
}

static Code discover(Engine &e,const Row* rows,int count) {
    std::map<int,int> votes;
    for (int h=0;h<count;++h) {
        const Row &a=rows[h];
        const int p=int(a.p),q=int(a.q);
        int failure=e.direct(a,true);
        for (int event=0;event<10;++event) {
            if (!(failure>>event&1)) continue;
            const bool end=event>=8;
            const int n=q+(end ? 0 : 2);
            const auto &w=e.outputs(p,a.f,n);
            const auto &pre=e.obligations(a,end)[event%8];
            Code y,z;
            bool seen[256]{};
            e.work+=1<<n;
            for (int x=0;x<int(w.size());++x) {
                ++e.work;
                if (end) {
                    ++e.work;
                    if (w[x]==w[x^(event==8 ? 1 : int(w.size())/2)]) continue;
                }
                ++e.work;
                if (!seen[w[x]]) {seen[w[x]]=true; y.push_back(w[x]); e.work+=2;}
            }
            for (int v=0;v<(1<<n);++v) {
                ++e.work;
                if ((pre[v/64]>>(v%64))&1) {z.push_back(v); ++e.work;}
            }
            int previous=0;
            for (bool high:{false,true}) {
                int m=separate(e,y,z,n,high);
                if (!m) continue;
                bool left=event==9 || (!end && reverse(m,n)<m);
                if (left) m=reverse(m,n);
                int op=describe(event,m,int(left && !end));
                if (op!=previous) {++votes[op]; ++e.work;}
                previous=op;
            }
        }
    }
    Code chosen;
    while (!votes.empty() && chosen.size()<6) {
        auto best=votes.begin();
        for (auto it=votes.begin();it!=votes.end();++it) {
            ++e.work;
            if (it->second>best->second) best=it;
        }
        chosen.push_back(best->first);
        votes.erase(best);
    }
    return chosen;
}

// Tune prefixes with a cold engine per option, using a common stream of joins.
API void fit(const Row* train,int n,const Row* tune,int m,U* out) {
    Time start=Clock::now();
    Engine e;
    Code learned=discover(e,train,n);
    out[0]=e.work; out[1]=learned.size();
    for (int j=0;j<int(learned.size());++j) out[2+j]=learned[j];
    out[8]=elapsed(start);
    int pos=10;
    for (int length=0;length<=int(learned.size());++length) {
        if (length>2 && length!=int(learned.size())) continue;
        Time now=Clock::now();
        Engine b;
        Code prefix(learned.begin(),learned.begin()+length);
        for (int j=0;j<m;++j) {
            if (!b.screen(tune[j],prefix)) b.direct(tune[j]);
        }
        out[pos++]=length;
        out[pos++]=b.work;
        out[pos++]=elapsed(now);
    }
    out[9]=(pos-10)/3;
}

API void evaluate(const Row* rows,const int* offsets,int n,const int* instructions,
                  int size,int dynamic,int* log,U* stats) {
    Time start=Clock::now();
    Engine e;
    Code program(instructions,instructions+size);
    if (dynamic) {
        int q=int(rows[0].q);
        // Endpoint width depends on the outer premise in the finite bound.
        program={describe(8,(1<<q)-1),describe(9,(1<<q)-1),describe(10,63)};
    }
    int lastq=int(rows[0].q);
    for (int h=0;h<n;++h) {
        for (int j=offsets[h];j<offsets[h+1];++j) {
            const Row &row=rows[j];
            if (dynamic && int(row.q)!=lastq) {
                lastq=int(row.q);
                program[0]=describe(8,(1<<lastq)-1);
                program[1]=describe(9,(1<<lastq)-1);
            }
            int reason=e.screen(row,program);
            if (reason) log[j]=reason;
            else {
                int loss=e.direct(row);
                if (loss<0) {log[j]=-2048; return;}
                log[j]=-loss;
                if (!loss) break;
            }
        }
        U* s=stats+6*h;
        s[0]=e.work; s[1]=e.built; s[2]=e.tried; s[3]=e.compiled;
        s[4]=elapsed(start); s[5]=e.allowed.size()+e.required.size()+e.windows.size();
    }
}
