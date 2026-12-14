// The archived 8H engine and thresholds are unchanged.
#include "../residual/paths.cpp"

namespace certificates {
enum Arm {Direct, Memo, Fresh, Reuse, Combined, Removed};
struct Leaf { U k,f,r,t; };
static_assert(sizeof(Leaf)==4*sizeof(U),"premise format");

// Verify one parent from scratch. A table hash alone never proves a law.
static bool check(Engine &e,const Leaf &a) {
    if (a.k<5 || a.k>6 || a.r>255 || a.t>255 || (a.f&1)) return false;
    int k=int(a.k),n=1<<k;
    if (k<6 && (a.f>>n)) return false;
    U right=(a.f^(a.f>>1))&0x5555555555555555ULL;
    U left=(a.f^(a.f>>(n/2)))&((U(1)<<(n/2))-1);
    e.work+=6;
    if (!right || !left) return false;
    int seen=0;
    for (int w=0;w<4*n;++w) {
        int triple=e.word(k,a.f,w,3);
        int update=e.word(3,a.r,w,k);
        ++e.work;
        seen|=1<<triple;
        if (e.read(a.f,update)!=e.read(a.t,triple)) return false;
    }
    return seen==255;
}

struct Registry {
    const Leaf* bank;
    int size;
    const uint8_t* orbit;
    std::vector<uint8_t> valid;
    U admissions=0, uses=0, charge=0;

    bool admit(Engine &e,int idx,bool fresh) {
        ++e.work;
        if (!fresh && valid[idx]) return true;
        ++admissions;
        if (!check(e,bank[idx])) return false;
        if (!fresh) {++e.work; valid[idx]=1;}
        return true;
    }
    bool prove(Engine &e,const Row &row,int i,int j,bool fresh) {
        U before=e.work;
        if (i<0 || i>=size || j<0 || j>=size) return false;
        const Leaf &a=bank[i], &b=bank[j];
        e.work+=14;
        if (a.k!=row.p || a.f!=row.f || a.r!=row.r || b.k!=row.q ||
            b.f!=row.g || b.t!=row.t || a.t!=b.r || a.r>255 || a.t>255 || b.t>255)
            return false;
        e.work+=3;
        int x=orbit[a.r],y=orbit[a.t],z=orbit[b.t];
        if (x==255 || y==255 || z==255 || x==y || y==z || x==z) return false;
        if (!admit(e,i,fresh) || !admit(e,j,fresh)) return false;
        ++uses;
        charge+=e.work-before;
        return true;
    }
};

static int bounded(Engine &e,const Row &a) {
    int code=e.screen(a,residual::compact);
    if (code) return code;
    for (int f=0;f<4;++f) {
        ++e.work;
        for (int event:residual::families[f]) {
            if (event<0) break;
            if (residual::inspect(e,a,event,f ? 4 : 2).rejected) return 12000+event;
        }
    }
    return 0;
}

API int trial(const Row* rows,const int* ids,const int* offsets,int n,int arm,
              const Leaf* bank,int size,const uint8_t* orbit,int* log,U* stats) {
    Time start=Clock::now();
    Engine e;
    const bool memo=arm==Memo || arm==Combined;
    const bool certificate=arm==Reuse || arm==Fresh || arm==Combined || arm==Removed;
    Registry registry{bank,size,orbit,{}};
    if (certificate && arm!=Fresh) {
        registry.valid.resize(size);
        e.work+=size;
    }
    std::map<U,std::pair<int,int>> answers;
    U hits=0, full=0, inherited=0;
    for (int h=0;h<n;++h) {
        for (int j=offsets[h];j<offsets[h+1];++j) {
            const Row &a=rows[j];
            int i1=ids[2*j],i2=ids[2*j+1];
            U key=(U(i1)<<32)|U(i2);
            int code=-1;
            if (memo) {
                ++e.work;
                auto it=answers.find(key);
                if (it!=answers.end()) {
                    const Row& prior=rows[it->second.first];
                    if (prior.p!=a.p || prior.q!=a.q || prior.f!=a.f ||
                        prior.g!=a.g || prior.r!=a.r || prior.t!=a.t) return 3;
                    e.work+=12;
                    code=it->second.second;
                    ++hits;
                }
            }
            if (code<0) {
                code=bounded(e,a);
                if (!code) {
                    if (certificate && !registry.prove(e,a,i1,i2,arm==Fresh)) return 1;
                    bool derived=certificate && arm!=Removed;
                    // all=true still constructs h and tests both endpoints
                    // and all output triples. Only the update loop is omitted.
                    int loss=e.direct(a,derived);
                    if (loss<0) return 2;
                    if (loss) {
                        if (loss&256) loss=256;
                        else if (loss&512) loss=512;
                        code=16384+loss;
                    } else if (derived) ++inherited;
                    else ++full;
                }
                if (memo) {++e.work; answers.emplace(key,std::make_pair(j,code));}
            }
            log[j]=code;
            if (!code) break;
        }
        U* s=stats+h*10;
        s[0]=e.work; s[1]=e.built; s[2]=registry.admissions; s[3]=registry.uses;
        s[4]=registry.charge; s[5]=full; s[6]=inherited; s[7]=hits;
        s[8]=answers.size(); s[9]=elapsed(start);
    }
    return 0;
}
} // namespace certificates
