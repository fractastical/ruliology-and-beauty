#include <stdint.h>
#include <string.h>

/*
 * Bit-exact C kernel matching `Ruliobiology.lean` (`develop` + `usedTriples`).
 * Evaluates a k=5, r=1 CA from seed `[seed_color]` up to `cap` steps.
 * Writes:
 *   *out_terminated: 1 if died in <= cap steps, else 0
 *   *out_n_stages:   number of live stages (<= cap if terminated, cap+1 otherwise)
 *   *out_max_width:  maximum trimmed width
 *   used_triples[125]: 1 if triple (l*25 + c*5 + r) was visited, else 0
 */
void develop_fast(
    const uint8_t *lut,
    int cap,
    uint8_t seed_color,
    int *out_terminated,
    int *out_n_stages,
    int *out_max_width,
    uint8_t *used_triples
) {
    /* Max width after `cap` steps from 1 cell is 2*cap + 1. Use static/stack buffers up to cap<=4096. */
    static _Thread_local uint8_t bufA[8200];
    static _Thread_local uint8_t bufB[8200];
    uint8_t *cur = bufA;
    uint8_t *nxt = bufB;

    memset(used_triples, 0, 125);
    cur[0] = seed_color;
    int len = 1;
    int max_w = 1;
    int stages = 0;

    for (int step_idx = 0; step_idx <= cap; ++step_idx) {
        if (len == 0) break;
        stages++;
        if (len > max_w) max_w = len;

        /* Scan n+2 windows of width 3 on padded [0, 0, cur[0..len-1], 0, 0] */
        int out_len = len + 2;
        int first_nz = -1;
        int last_nz = -1;

        for (int j = 0; j < out_len; ++j) {
            uint8_t l = (j >= 2 && j - 2 < len) ? cur[j - 2] : 0;
            uint8_t c = (j >= 1 && j - 1 < len) ? cur[j - 1] : 0;
            uint8_t r = (j < len) ? cur[j] : 0;
            int idx = (int)l * 25 + (int)c * 5 + (int)r;
            used_triples[idx] = 1;
            if (step_idx < cap) {
                uint8_t v = lut[idx];
                nxt[j] = v;
                if (v != 0) {
                    if (first_nz < 0) first_nz = j;
                    last_nz = j;
                }
            }
        }

        if (step_idx == cap) break;

        if (first_nz < 0) {
            len = 0;
        } else {
            int new_len = last_nz - first_nz + 1;
            if (first_nz > 0) {
                memmove(nxt, nxt + first_nz, (size_t)new_len);
            }
            uint8_t *tmp = cur;
            cur = nxt;
            nxt = tmp;
            len = new_len;
        }
    }

    *out_n_stages = stages;
    *out_terminated = (stages <= cap) ? 1 : 0;
    *out_max_width = max_w;
}
