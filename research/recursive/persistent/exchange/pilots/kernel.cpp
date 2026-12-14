// Exploratory trials only. Runs on locally generated inputs.
// Deterministic, disposable construction searches. No access to files or the judge.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>

using namespace std;
using U = uint64_t;
struct Random {
    U x;
    unsigned next() {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        return unsigned(x >> 32);
    }
    int pick(int k) { return int(next() % k); }
};
struct Change {
    int a,b,u,v,old,fresh;
    int gain() const {return old-fresh;}
};

// Coloring uses the number of monochromatic incident edges.
struct Graph {
    int n, colors;
    vector<vector<int>> adj;
    vector<int> x, bad;
    int cost;
    Graph(int n, int c): n(n), colors(c), adj(n), x(n), bad(n) {}
    void read() {
        int m; cin >> m;
        while(m--) {
            int a,b; cin >> a >> b;
            adj[a].push_back(b); adj[b].push_back(a);
        }
    }
    void start(Random& r) {
        for(int& c:x) c=r.pick(colors);
        cost=0;
        for(int i=0;i<n;i++) {
            int v=0;
            for(int j:adj[i]) v+=x[i]==x[j];
            cost+=v; bad[i]=v;
        }
        cost/=2;
    }
    Change sample(int a,Random& r) {
        int u=r.pick(colors-1); u+=u>=x[a];
        int v=0;
        for(int j:adj[a]) v+=x[j]==u;
        return {a,a,u,u,bad[a],v};
    }
    void apply(const Change& m) {
        for(int j:adj[m.a]) bad[j]+=(x[j]==m.u)-(x[j]==x[m.a]);
        x[m.a]=m.u; bad[m.a]=m.fresh; cost-=m.gain();
    }
};

// A permutation forbids repeated signed differences at each listed separation.
// Update only intervals touching an exchanged endpoint when probing a swap.
struct Sequence {
    int n, colors, h;
    vector<int> gaps, x, bad, freq;
    vector<vector<int>> banned, incidence;
    int cost;
    Sequence(int n,int h):n(n),colors(n),h(h),gaps(h),x(n),bad(n),freq(2*n*h),
                         banned(n,vector<int>(n)),incidence(n) {}
    void read() {
        for(int k=0;k<h;++k) {
            cin >> gaps[k];
            for(int a=0;a+gaps[k]<n;a++) {
                incidence[a].push_back(k*n+a);
                incidence[a+gaps[k]].push_back(k*n+a);
            }
        }
        int m; cin >> m;
        while(m--) { int i,j; cin >> i >> j; banned[i][j]=1; }
    }
    int bin(int t) const {
        int k=t/n, a=t%n;
        return 2*n*k+n+x[a+gaps[k]]-x[a];
    }
    void pressure() {
        for(int i=0;i<n;i++) bad[i]=banned[i][x[i]];
        for(int k=0;k<h;k++) for(int a=0;a+gaps[k]<n;a++) {
            int b=a+gaps[k], w=freq[2*n*k+n+x[b]-x[a]]-1;
            bad[a]+=w; bad[b]+=w;
        }
    }
    void start(Random& r) {
        iota(x.begin(),x.end(),0);
        for(int i=n-1;i>0;i--) swap(x[i],x[r.pick(i+1)]);
        fill(freq.begin(),freq.end(),0); cost=0;
        for(int i=0;i<n;i++) cost+=banned[i][x[i]];
        for(int k=0;k<h;k++) for(int a=0;a+gaps[k]<n;a++)
            cost+=freq[bin(k*n+a)]++;
        pressure();
    }
    Change sample(int a,Random& r) {
        int b=r.pick(n-1); b+=b>=a;
        int terms[128],count=0;
        for(int t:incidence[a]) terms[count++]=t;
        for(int t:incidence[b]) if(t%n!=a && t%n+gaps[t/n]!=a) terms[count++]=t;
        int old=banned[a][x[a]]+banned[b][x[b]];
        int fresh=banned[a][x[b]]+banned[b][x[a]];
        for(int i=0;i<count;i++) old+=--freq[bin(terms[i])];
        swap(x[a],x[b]);
        for(int i=0;i<count;i++) fresh+=freq[bin(terms[i])]++;
        for(int i=0;i<count;i++) --freq[bin(terms[i])];
        swap(x[a],x[b]);
        for(int i=0;i<count;i++) ++freq[bin(terms[i])];
        return {a,b,x[b],x[a],old,fresh};
    }
    void apply(const Change& m) {
        swap(x[m.a],x[m.b]); cost-=m.gain();
        fill(freq.begin(),freq.end(),0);
        for(int k=0;k<h;k++) for(int a=0;a+gaps[k]<n;a++)
            freq[bin(k*n+a)]++;
        pressure();
    }
};

struct Program {
    int batch, stop, tenure, noise, restart, uphill, recent, age, seen, broken;
    void read() {
        cin >> batch >> stop >> tenure >> noise >> restart
            >> uphill >> recent >> age >> seen >> broken;
    }
};

template<class Domain>
void solve(Domain& d, const Program& p, int cap, U seed, int span) {
    Random rng{seed};
    int n=d.n,c=d.colors;
    int paid=0, trials=0, moves=0, starts=0, stall=0, best=100000000, record=best;
    vector<int> last(n*c),touched(n),count(n*c),active(n),witness(n);
    int age=0, close=0, near=0, next=0, flat=0, better=0, loss=0, volume=0, improve=0, moved=0;
    int boundary=span?span:cap;
    while(paid<cap) {
        if(span && paid==boundary) {
            cout << record << ' ' << d.cost << ' ' << age << ' ' << close << ' ' << near << ' ' << next << ' ' << flat << ' ' << better << ' ' << loss << ' ' << volume << ' ' << improve << ' ' << moved << ' ';
            close=near=next=flat=better=loss=volume=improve=moved=0;
            boundary+=span;
        }
        if(!starts || (p.restart && stall>=p.restart)) {
            if(paid+n>cap) break;
            paid+=n; ++starts; d.start(rng);
            fill(last.begin(),last.end(),-1000000);
            fill(touched.begin(),touched.end(),-1000000);
            fill(count.begin(),count.end(),0);
            stall=0; best=d.cost;
            if(best<record) { record=best; witness=d.x; }
            if(!best) break;
        }
        if(paid>=cap) break;
        int options=0;
        for(int a=0;a<n;a++) if(d.bad[a]) active[options++]=a;
        int high=-1000000000,ties=0;
        Change pick{};
        int width=p.batch<0 ? (-p.batch)*(c-1) : p.batch;
        for(int i=0;i<width && paid<boundary;i++) {
            auto m=d.sample(active[rng.pick(options)],rng);
            ++trials; ++paid;
            if(span) {
                ++age;
                int v=d.cost-m.gain();
                close+=v==1; near+=v==2; next+=v==3;
                flat+=v==d.cost; better+=v<d.cost; loss+=v-d.cost; volume+=d.cost;
            }
            int l=m.a*c+m.u, r=m.b*c+m.v;
            int wait=moves-max(last[l],last[r]);
            int since=moves-max(touched[m.a],touched[m.b]);
            int risk=min(10,max(count[l],count[r]));
            int score=100*m.gain() + p.broken*m.old - p.seen*risk
                -p.recent*max(0,p.tenure-wait)+p.age*min(since,10)
                + (p.noise ? rng.pick(p.noise+1) : 0);
            if(score>high) {pick=m; high=score; ties=1;}
            else if(score==high && !rng.pick(++ties)) pick=m;
            if(score>=p.stop) break;
        }
        ++stall;
        if(pick.gain()<0 && rng.pick(100)>=p.uphill) continue;
        ++moves;
        moved++;
        for(int x:{pick.a,pick.b}) {
            last[x*c+d.x[x]]=moves;
            touched[x]=moves;
            count[x*c+d.x[x]]++;
            if(pick.a==pick.b) break;
        }
        d.apply(pick);
        if(d.cost<best) {best=d.cost; stall=0;}
        if(d.cost<record) {record=d.cost; witness=d.x; age=0; improve++;}
        if(!record) break;
    }
    cout << record << ' ' << paid << ' ' << trials << ' ' << moves << ' ' << starts;
    for(int v:witness) cout << ' ' << v;
    cout << '\n';
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int which,n,k,cap,m,span;
    U seed;
    while(cin >> which >> n >> k >> cap >> seed >> m >> span) {
        Graph g(n,k); Sequence s(n,k);
        if(which) s.read(); else g.read();
        for(int i=0;i<m;i++) {
            Program p; p.read();
            if(which) solve(s,p,cap,seed,span);
            else solve(g,p,cap,seed,span);
        }
    }
}
