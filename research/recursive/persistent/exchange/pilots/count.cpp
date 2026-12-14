// Exploratory trials only. Runs on locally generated inputs.
// Prefix proofs. One charged inference expands one legal prefix, including leaves.
#include <array>
#include <cstdint>
#include <iostream>
#include <vector>
#include <algorithm>
#include <type_traits>
#include <cstdlib>

using namespace std;
using U = uint64_t;
constexpr int L=24;

struct Coloring {
    int n;
    unsigned rows[L]{}, assigned[L]{};
    vector<int> pred[L];
    unsigned step(int i) const {
        unsigned m=rows[i];
        for(int v:pred[i]) m &= ~assigned[v];
        return m;
    }
    void put(int i,int c) { assigned[i]=1u<<c; }
    void pop(int,int) {}
};

struct Dots {
    int n;
    unsigned rows[L]{}, occupied=0;
    int word[L]{};
    U intervals[L]{};
    unsigned step(int i) const {
        unsigned m=rows[i]&~occupied;
        for(int j=0;j<i;++j) m &= ~unsigned(intervals[i-j]>>(n-word[j]));
        return m;
    }
    void toggle(int i,int c) {
        occupied ^= 1u<<c;
        for(int j=0;j<i;++j) intervals[i-j] ^= U(1)<<(n+c-word[j]);
    }
    void put(int i,int c) { word[i]=c; toggle(i,c); }
    void pop(int i,int c) { toggle(i,c); }
};

struct Variety {
    int n;
    struct Factor {
        int u,v;
        unsigned denied[L][L]{};
    };
    unsigned rows[L]{};
    int value[L]{};
    vector<Factor> fs[L];
    void load(){
        int q,m;
        if(!(cin>>q>>m) || q<2 || q>L || m<0 || m>1000) exit(2);
        for(int i=0;i<n;i++) if(rows[i]>=(1u<<q)) exit(2);
        for(int j=0;j<m;j++){
            int t,u,v,a,b,c;
            if(!(cin>>t>>u>>v>>a>>b>>c)|| u<0||v<0||u>=t||v>=t||t>=n||
               a<0||a>=q||b<0||b>=q||c<0||c>=q) exit(2);
            auto& h=fs[t].emplace_back(); h.u=u; h.v=v;
            for(int x=0;x<q;x++) for(int y=0;y<q;y++)
                h.denied[x][y]=1u<<((a*x*y+b*x+c)%q);
        }
    }
    unsigned step(int i) const {
        unsigned mask=rows[i];
        for(auto& f:fs[i]) mask &= ~f.denied[value[f.u]][value[f.v]];
        return mask;
    }
    void put(int i,int c){ value[i]=c; }
    void pop(int,int) {}
};

int index_of(unsigned bit) {
    static const int table[] = {0,1,28,2,29,14,24,3,30,22,20,15,25,17,4,8,
                                31,27,13,23,21,19,16,7,26,12,18,6,11,5,10,9};
    return table[(bit*0x077CB531u)>>27];
}

template<class Model>
struct Counter {
    Model model;
    U nodes=0, leaves=0, limit;
    int preview;
    vector<int> log;
    void paths(int samples,U& seed) {
        for(int j=0;j<samples;j++) {
            int i=0;
            while(i<model.n) {
                unsigned m=model.step(i);
                if(!m) break;
                int count=0;
                for(unsigned t=m;t;t&=t-1) ++count;
                log.push_back(count);
                seed^=seed<<13; seed^=seed>>7; seed^=seed<<17;
                int left=int((seed>>32)%count);
                while(left--) m&=m-1;
                model.put(i++,index_of(m & -m));
            }
            log.push_back(0);
        }
    }
    void visit(int i) {
        ++nodes;
        unsigned m = i==model.n ? 0 : model.step(i);
        if(i==model.n) ++leaves;
        if(nodes<=U(preview)) {
            int degree=0;
            for(unsigned p=m;p;p&=p-1) ++degree;
            log.push_back(degree);
        }
        while(m && nodes<limit) {
            int c=index_of(m & -m);
            m &= m-1;
            model.put(i,c);
            visit(i+1);
            model.pop(i,c);
        }
    }
    void run(int n,int size,U cap) {
        model.n=n; preview=size; limit=cap;
        for(int i=0;i<n;i++) if(!(cin>>model.rows[i]) || model.rows[i] >= (1u<<n)) exit(2);
        if constexpr (is_same_v<Model,Coloring>) {
            for(int i=0;i<n;i++) {
                unsigned bits;
                if(!(cin>>bits) || bits >= (1u<<i)) exit(2);
                for(int j=0;j<i;j++) if(bits&(1u<<j)) model.pred[i].push_back(j);
            }
        }
        if constexpr (is_same_v<Model,Variety>) model.load();
        if(size<0) {
            U seed;
            if(!(cin>>seed)||!seed) exit(2);
            paths(-size,seed);
        } else visit(0);
        cout << nodes << ' ' << leaves;
        for(int x:log) cout << ' ' << x;
        cout << '\n';
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int kind,n,k;
    U limit;
    while(cin>>kind>>n>>k>>limit) {
        if(n<3 || n>L || k< -1000 || k>1000000 || !limit || limit>1000000000) return 2;
        if(!kind) Counter<Coloring>().run(n,k,limit);
        else if(kind==1 && k>=0) Counter<Dots>().run(n,k,limit);
        else if(kind==2) Counter<Variety>().run(n,k,limit);
        else return 2;
    }
}
