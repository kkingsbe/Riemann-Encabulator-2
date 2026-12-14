// Inputs use the byte order of depth/enumerate.cpp. No admission here.
#include <cstdint>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

API void slide(int p, const uint8_t *a, int q, const uint8_t *b, uint8_t *h) {
    const int mask = (1 << p) - 1;
    for (int x = 0; x < (1 << (p + q - 1)); ++x) {
        int key = 0;
        for (int j = 0; j < q; ++j)
            key |= a[(x >> j) & mask] << j;
        h[x] = b[key];
    }
}

API int support(int n, const uint8_t *h, int width) {
    int seen = 0;
    for (int x = 0; x < (n << (width - 1)); ++x) {
        int word = 0;
        for (int j = 0; j < width; ++j)
            word = (word << 1) | h[(x >> j) & (n - 1)];
        seen |= 1 << word;
    }
    return seen;
}
