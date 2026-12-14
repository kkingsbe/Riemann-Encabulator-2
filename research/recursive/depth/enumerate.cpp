// Independent local enumeration. One byte per truth value, bit-reversed words.
#include <cstdint>
#include <vector>
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

static int rule(int r, int i) {
    return (r >> (((i & 1) << 2) | (i & 2) | ((i & 4) >> 2))) & 1;
}

EXPORT int enumerate_join(int p, const uint8_t* a, int q, const uint8_t* b,
                          int r, int t, uint8_t* h) {
    int k = p + q - 1;
    if (p < 2 || q < 2 || k > 22) return -1;
    const int n = 1 << k, mask = (1 << p) - 1;
    for (int i = 0; i < n; ++i) {
        int key = a[i & mask] | (a[(i >> 1) & mask] << 1);
        if (q >= 3) key |= a[(i >> 2) & mask] << 2;
        if (q >= 4) key |= a[(i >> 3) & mask] << 3;
        for (int j = 4; j < q; ++j) key |= a[(i >> j) & mask] << j;
        h[i] = b[key];
    }
    if (h[0]) return -2;
    int left = 0, right = 0;
    for (int i = 0; i < n/2; ++i) {
        left |= h[i] ^ h[i+n/2];
        right |= h[2*i] ^ h[2*i+1];
    }
    if (!left || !right) return 1;
    // Reuse only the update of the raw input, independent of either map.
    static thread_local int last = -1;
    static thread_local std::vector<int> raw;
    if (last != r || int(raw.size()) != 4*n) {
        last = r;
        raw.resize(4*n);
        raw[0] = (r & 1) ? n-1 : 0;
        for (int i = 1; i < 4*n; ++i)
            raw[i] = ((raw[i >> 1] << 1) & (n-1)) | rule(r, i);
    }
    int update[8];
    for (int j = 0; j < 8; ++j) update[j] = rule(t, j);
    int seen = 0, bad = 0;
    for (int i = 0; i < 4*n; ++i) {
        int word = (h[i >> 2] << 2) | (h[(i >> 1) & (n-1)] << 1) | h[i & (n-1)];
        seen |= 1 << word;
        bad |= h[raw[i]] ^ update[word];
    }
    if (bad) return -3;
    return seen == 255 ? 0 : 2;
}
