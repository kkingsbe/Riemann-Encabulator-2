// Study 8H-B audit. Natural word order and the opposite parenthesization.
#include <cstdint>
#include <vector>
#include <algorithm>
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

// A compact set of raw words used only by the independent audit.
static unsigned int rev(unsigned int x, int k) {
    unsigned int y = 0;
    for (int i=0; i<k; ++i) y = (y << 1) | ((x >> i) & 1U);
    return y;
}

EXPORT int inspect(int p, uint64_t a, int q, uint64_t b, int w, uint64_t c,
                   int source, int target, uint8_t* digest_input) {
    if (p < 4 || q < 4 || w < 4 || p > 6 || q > 6 || w > 6) return -1;
    const int k = p+q+w-2, n = 1 << k, suffix = q+w-1;
    uint8_t bc[2048];
    for (int x = 0; x < (1 << suffix); ++x) {
        int code = 0;
        for (int i = 0; i < w; ++i) code |= int((b >> ((x >> i) & ((1 << q)-1))) & 1) << i;
        bc[x] = (c >> code) & 1;
    }
    static thread_local std::vector<int> reversed, updates;
    static thread_local int last = -1;
    if (int(reversed.size()) != n) {
        reversed.resize(n);
        for (int x = 0; x < n; ++x) reversed[x] = rev(x,k);
    }
    if (int(updates.size()) != 4*n || last != source) {
        updates.resize(4*n);
        updates[0] = (source & 1) ? n-1 : 0;
        for (int x = 1; x < 4*n; ++x)
            updates[x] = ((updates[x >> 1] << 1) | ((source >> (x & 7)) & 1)) & (n-1);
        last = source;
    }
    std::vector<uint8_t> h(n);
    std::vector<int> middle(n);
    middle[0] = 0; // verified normalization
    for (int x = 0; x < n; ++x) {
        middle[x] = ((middle[x >> 1] << 1) | int((a >> (x & ((1 << p)-1))) & 1))
                    & ((1 << suffix)-1);
        digest_input[reversed[x]] = h[x] = bc[middle[x]];
    }
    if (h[0]) return -2;
    int lo = 0, hi = 0, outputs = 0, bad = 0;
    for (int x = 0; x < n; ++x) {
        lo |= h[x] ^ h[x^1];
        hi |= h[x] ^ h[x^(n >> 1)];
    }
    for (int x = 0; x < 4*n; ++x) {
        int word = h[x & (n-1)] | (h[(x >> 1) & (n-1)] << 1) | (h[x >> 2] << 2);
        bad |= h[updates[x]] ^ ((target >> word) & 1);
        outputs |= 1 << word;
    }
    if (bad) return -3;
    if (!lo || !hi) return 1;
    return outputs == 255 ? 0 : 2;
}
