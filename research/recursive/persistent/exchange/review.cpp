// Independent proof checker. Read the original equations, never solver tables.
// A proof gives the split coordinate at each internal node in preorder.
#include <array>
#include <string>
#include <iostream>
#include <vector>
#include <ctime>
#include <cstdlib>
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


namespace {
struct Domain {
    int size=0;
    int values[8]{};
};
using Box=array<Domain, 31>;
struct Equation { int peer,c; };

struct Reader {
    int n,prime;
    bool fields;
    vector<Equation> rules[31];
    string tape;
    int spent=0,index=1;

    bool excludes(int x,int y,int c) const {
        return fields ? (x*y-c)%prime==0 : x==y;
    }

    int check_node(Box box) {
        check(++spent<=1000000);
        // A size of -1 means all constraints from the fixed site were sent.
        while(true) {
            int site=n-1;
            while(site>=0 && box[site].size!=1) --site;
            if(site<0) break;
            int x=box[site].values[0];
            box[site].size=-1;
            for(auto eq:rules[site]) {
                Domain& d=box[eq.peer];
                if(d.size<0) continue;
                int kept=0;
                for(int j=0;j<d.size;j++) {
                    int y=d.values[j];
                    if(!excludes(x,y,eq.c)) d.values[kept++]=y;
                }
                if(!kept) return 0;
                d.size=kept;
            }
        }
        int open=0;
        for(int i=0;i<n;i++) open+=box[i].size>1;
        if(!open) return 1;
        check(size_t(index)<tape.size());
        auto p=string("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef").find(tape[index++]);
        check(p<size_t(n)&&box[p].size>1);
        Domain list=box[p];
        int total=0;
        box[p].size=1;
        for(int j=0;j<list.size;j++) {
            box[p].values[0]=list.values[j];
            total+=check_node(box);
        }
        return total;
    }

    void verify(int arms) {
        fields=readint(0,1);
        n=readint(2,31);
        prime=readint(2,8);
        check(!fields||prime==7);
        int m=readint(0,n*(n-1)/2);
        Box box{};
        for(int i=0;i<n;i++) {
            auto& d=box[i];
            d.size=readint(1,prime);
            int last=fields?0:-1;
            for(int j=0;j<d.size;j++)
                last=d.values[j]=readint(last+1,prime-1);
        }
        bool seen[31][31]{};
        while(m--) {
            int i=readint(1,n-1),j=readint(0,i-1);
            check(!seen[i][j]);
            seen[i][j]=true;
            int c=fields?readint(1,prime-1):0;
            rules[i].push_back({j,c});
            rules[j].push_back({i,c});
        }
        while(arms--) {
            int cost=readint(1,1000000),count=readint(0,cost);
            check(bool(cin>>tape)&&tape[0]=='.'&&tape.size()<=size_t(cost));
            spent=0;
            index=1;
            check(check_node(box)==count&&spent==cost&&size_t(index)==tape.size());
        }
    }
};
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    double start=cpu();
    int arms=readint(1,128),items=readint(1,10000);
    for(int i=0;i<items;i++) Reader{}.verify(arms);
    string extra;
    check(!(cin>>extra));
    cout<<arms*items<<'\n';
    cerr.precision(12);
    cerr<<cpu()-start<<'\n';
}
