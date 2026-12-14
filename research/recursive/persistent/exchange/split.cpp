// The solver only sees finite lists and symmetric exclusions. The only
// learned input is a bounded vector of integer coefficients.
#include <iostream>
#include <algorithm>
#include <cstdint>
#include <ctime>
#include <cstdlib>
#include <string>
#include <vector>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

using namespace std;
double cpu() {
#ifdef _WIN32
    FILETIME a,b,k,u;
    if(!GetProcessTimes(GetCurrentProcess(),&a,&b,&k,&u)) exit(3);
    return ((double(k.dwHighDateTime)+u.dwHighDateTime)*4294967296.0 +
            k.dwLowDateTime+double(u.dwLowDateTime))/1e7;
#else
    return double(clock())/CLOCKS_PER_SEC;
#endif
}
void check(bool ok) { if(!ok) exit(2); }
int readint(int lo,int hi) {
    int x;
    check(bool(cin>>x)&&x>=lo&&x<=hi);
    return x;
}

using U=uint64_t;
constexpr int N=32,Q=8,D=21;
int n,q,sizeOf[256],first[256];
struct State {int a[N];};
struct Pair {int j,mask[Q];};
vector<Pair> neighbours[N];
int w[D];
U countsol,nodes;
string proof;
const string labels="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef";

int choose(const State& s,unsigned v) {
    long long best=-9000000000000000LL;
    int target=-1;
    // Estimate pressure on each possible value, then average over the list.
    int h0[N]={},danger[N][Q]={};
    for(int i=0;i<n;i++) if(v>>i&1) {
        for(auto& p:neighbours[i]) if(v>>p.j&1)
            for(int r=s.a[i];r;r&=r-1) {
                int x=first[r],d=sizeOf[p.mask[x]&s.a[p.j]];
                danger[i][x]+=120*d/sizeOf[s.a[p.j]];
            }
        for(int r=s.a[i];r;r&=r-1) h0[i]+=danger[i][first[r]];
        h0[i]/=sizeOf[s.a[i]];
    }
    for(int i=0;i<n;i++) if(v>>i&1) {
        int m=s.a[i], k=sizeOf[m], degree=0,active=0,del=0,shrink=0,tight=0,force=0;
        int impact[Q]={},rays=0, chain=0, loss=0,crit=0,fan[Q]={};
        for(auto& p:neighbours[i]) if(v>>p.j&1) {
            degree++;
            int a=s.a[p.j],h=sizeOf[a],cuts=0;
            for(int r=m;r;r&=r-1) {
                int x=first[r],d=sizeOf[p.mask[x]&a];
                cuts+=d;
                int e=h0[p.j]*d;
                chain+=e/h;
                fan[x]+=e/h;
                crit+=e/h/h;
                for(int t=a&p.mask[x];t;t&=t-1)loss+=(h0[p.j]-danger[p.j][first[t]])/h;
                impact[x]+=120*d/h;
                force+=d&&d+1>=h?1:0;
            }
            if(!cuts)continue;
            active++;
            del+=cuts;
            shrink+=120*cuts/h;
            tight+=120*cuts/h/h;
            rays+=120/h;
        }
        int lo=100000,hi=0,light=1000000;
        for(int r=m;r;r&=r-1) {
            int z=impact[first[r]];
            light=min(light,fan[first[r]]);lo=min(lo,z);hi=max(hi,z);
        }
        // The fixed feature order is part of the deployment contract.
        int f[]={k,degree,active,120*del/k,shrink/k,tight/k,force*120/k,lo,hi,
                 rays,active*120/k,shrink/k/k,degree*120/k,chain/k,loss/k,crit/k,light,chain/k/k,lo/k,tight/k/k,force*120/k/k};
        static_assert(sizeof(f)/sizeof(f[0])==D);
        long long g=0;
        for(int j=0;j<D;j++)g+=(long long)w[j]*f[j];
        if(g>best){best=g;target=i;}
    }
    return target;
}
void visit(State s,unsigned v) {
    check(++nodes<=1000000);
    // A node closes all forced assignments before the next split.
    for(;;){
        if(!v){countsol++;return;}
        int i=0;
        while(i<n&&(!(v>>i&1)||sizeOf[s.a[i]]>1))i++;
        if(i==n)break;
        v^=1u<<i;
        int x=first[s.a[i]];
        for(auto& p:neighbours[i]) if(v>>p.j&1) {
            s.a[p.j]&=~p.mask[x];if(!s.a[p.j])return;
        }
    }
    int i=choose(s,v);
    proof+=labels[i];
    for(int r=s.a[i];r;r&=r-1) {
        State t=s;
        t.a[i]=r&-r;
        visit(t,v);
    }
}
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    double start=cpu();
    for(int i=1;i<256;i++) {
        sizeOf[i]=sizeOf[i>>1]+(i&1);
        first[i]=i&1?0:first[i>>1]+1;
    }
    int b=readint(1,128),len=readint(1,10000);
    vector<vector<int>> weights(b,vector<int>(D));
    for(auto& a:weights) for(auto& h:a) h=readint(-1000000,1000000);
    while(len--) {
        n=readint(2,N-1);
        q=readint(2,Q);
        int m=readint(0,n*(n-1)/2);
        State s{};
        for(int i=0;i<n;i++) {
            s.a[i]=readint(1,(1<<q)-1);
            neighbours[i].clear();
        }
        while(m--) {
            int i=readint(1,n-1),j=readint(0,i-1);
            Pair p{},r{};
            p.j=j;
            r.j=i;
            for(int x=0;x<q;x++) {
                p.mask[x]=readint(0,(1<<q)-1);
                for(int y=0;y<q;y++) if(p.mask[x]>>y&1) r.mask[y]|=1<<x;
            }
            neighbours[i].push_back(p);
            neighbours[j].push_back(r);
        }
        for(auto& a:weights) {
            copy(a.begin(),a.end(),w);
            nodes=countsol=0;
            proof.clear();
            visit(s,(1u<<n)-1);
            cout<<nodes<<' '<<countsol<<" ."<<proof<<'\n';
        }
    }
    cerr.precision(12);
    cerr<<cpu()-start<<'\n';
}
