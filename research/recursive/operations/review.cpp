// Independent natural-order recurrence, unbalanced final grouping and local equations.
#include <cstdint>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

using Table = std::vector<uint8_t>;

static Table chain(const Table& a, const Table& b) {
    const int n = int(a.size()*b.size()/2);
    Table h(n);
    std::vector<int> key(n);
    // Each input map sends the all-zero window to zero.
    for (int x=1; x<n; ++x) {
        key[x] = ((key[x/2] << 1) | a[x % a.size()]) & (int(b.size())-1);
        h[x] = b[key[x]];
    }
    return h;
}

static int ends(const Table& h) {
    int low=0, high=0, n=int(h.size());
    for (int i=0; i<n/2; ++i) {
        low |= h[i*2] ^ h[i*2+1];
        high |= h[i] ^ h[i+n/2];
    }
    return low && high;
}

static void shape(const Table& h, int* dst) {
    const int mask=int(h.size())-1;
    dst[0] = mask+1;
    dst[1] = ends(h);
    int triples=0, words=0;
    for (int i=0; i<8*(mask+1); ++i) {
        int v=h[i & mask] | (h[(i/2) & mask]<<1) | (h[(i/4) & mask]<<2);
        triples |= 1 << v;
        words |= 1 << (v | (h[i/8]<<3));
    }
    dst[2] = triples == 255;
    dst[3] = words;
}

API int check(const int* widths, const uint64_t* codes, int r, int t,
              int* facts, uint8_t* output) {
    Table a[4];
    for (int i=0; i<4; ++i) {
        if (widths[i]<4 || widths[i]>6 || (codes[i]&1)) return -1;
        for (int x=0; x<(1<<widths[i]); ++x)
            a[i].push_back((codes[i]>>x)&1);
    }
    Table bc=chain(a[1],a[2]), abc=chain(a[0],bc);
    shape(chain(a[0],a[1]),facts);
    shape(bc,facts+4);
    shape(chain(a[2],a[3]),facts+8);
    shape(abc,facts+12);
    shape(chain(bc,a[3]),facts+16);
    Table h=chain(abc,a[3]);
    const int n=int(h.size());
    static thread_local std::vector<int> updates, reverse;
    static thread_local int last=-1;
    if (int(updates.size())!=4*n || last!=r) {
        last=r;
        updates.resize(4*n);
        updates[0]=(r&1) ? n-1 : 0;
        for (int i=1; i<4*n; ++i)
            updates[i]=((updates[i/2]<<1) | ((r>>(i&7))&1)) & (n-1);
    }
    int seen=0, bad=0;
    for (int x=0; x<4*n; ++x) {
        int triple=h[x & (n-1)] | (h[(x/2) & (n-1)]<<1) | (h[x/4]<<2);
        seen |= 1<<triple;
        bad |= h[updates[x]] ^ ((t>>triple)&1);
    }
    if (bad || h[0]) return -2;
    if (!ends(h)) return 1;
    if (seen!=255) return 2;
    if (int(reverse.size())!=n) {
        reverse.resize(n);
        for (int i=1; i<n; ++i) reverse[i]=(reverse[i/2]>>1) | ((i&1)*(n/2));
    }
    for (int i=0; i<n; ++i) output[reverse[i]]=h[i];
    return 0;
}
