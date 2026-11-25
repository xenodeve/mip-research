// Build (no GPU, no llama-server): a tree with llama.cpp 1deefcca3's include/, ggml/include/, common/log.h and vendor/nlohmann/, plus
// common/mip-channel.{h,cpp} taken from mip-channel.patch; then, in a VS x64 prompt from that tree:
//   cl /std:c++17 /EHsc /O2 /I include /I ggml\include /I common /I vendor shim-harness.cpp common\mip-channel.cpp ws2_32.lib
// Run by tools/test_mip_shim_harness.py (MIP_SHIM_HARNESS=<the exe>) and scripts/pc/signal_bench.py (the bench mode).
// The MIP shim outside llama-server: its own translation unit (common/mip-channel.cpp) linked with stubs of llama_sampler_init and the
// log, driven the way common_sampler drives the head of a chain: the prompt through accept, then per step apply on the whole vocabulary
// in id order, a greedy pick, accept. Fake vocabulary of 64 ids: logit 5 for id 50, 3 for id 21, 0 otherwise; at step 2, id 30 gets 10.
// Prints one line per step: the picked id and the logits the shim left for ids 12, 21, 40, 50.
// Environment (2026-11-25, the engine's signals; none set: the run is the one above, line for line):
//   HARNESS_TOPK=k     the rest of a chain after the shim: sort, keep the k most probable, softmax them into p, draw the first (greedy),
//                      on the same array, so the shim's `cand` reads what a real chain leaves
//   HARNESS_DRAFT_AT=s after step s's accept, a fake drafter reports the draft [7, 8, 9] with 1 token accepted (mip_channel_note_draft)
//   the shim always gets the seed 4242 (mip_channel_set_seed): it goes on the wire only with MIP_CHANNEL_SIGNALS naming `cand`
// Bench: `shim_harness bench <n_vocab> <steps> <mip_id>`: random logits over n_vocab ids, prints the mean microseconds of the shim's
// apply + accept per step (the socket write included) as one JSON line; the greedy pick is outside the timed part.
#include "llama.h"
#include "log.h"
#include "mip-channel.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

int common_log_get_verbosity_thold(void) { return 10; }
struct common_log * common_log_main() { return nullptr; }
void common_log_add(struct common_log *, enum ggml_log_level, const char * fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
}
struct llama_sampler * llama_sampler_init(struct llama_sampler_i * iface, llama_sampler_context_t ctx) {
    return new llama_sampler{ iface, ctx };
}

// the rest of a chain: top-k, softmax (temperature 1), greedy draw; in place, as llama.cpp's samplers work on common_sampler's cur_p
static void rest_of_chain(llama_token_data_array & a, size_t k) {
    std::sort(a.data, a.data + a.size, [](const llama_token_data & x, const llama_token_data & y) { return x.logit > y.logit; });
    a.size = std::min(a.size, k);
    a.sorted = true;
    const float mx = a.data[0].logit;
    double sum = 0.0;
    for (size_t i = 0; i < a.size; ++i) {
        a.data[i].p = std::isinf(a.data[i].logit) ? 0.0f : std::exp(a.data[i].logit - mx);
        sum += a.data[i].p;
    }
    for (size_t i = 0; i < a.size; ++i) {
        a.data[i].p = (float) (a.data[i].p / sum);
    }
    a.selected = 0;
}

static int bench(int n_vocab, int n_steps, const char * mip_id) {
    llama_sampler * s = mip_channel_init(mip_id);
    if (!s) {
        fprintf(stderr, "no shim (MIP_CHANNEL unset?)\n");
        return 2;
    }
    mip_channel_set_seed(s, 4242);
    for (llama_token t : { 1, 2, 3 }) {
        s->iface->accept(s, t);
    }
    std::vector<llama_token_data> cur(n_vocab);
    unsigned long long x = 88172645463325252ULL;
    double total_us = 0.0;
    const bool peaked = std::getenv("HARNESS_BENCH_PEAKED") != nullptr;   // every 1000th id 25 above the rest (a few likely tokens)
    for (int step = 0; step < n_steps; ++step) {
        for (int i = 0; i < n_vocab; ++i) {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            cur[i] = { i, (float) ((x >> 40) % 100000) / 5000.0f - 10.0f + ((peaked && i % 1000 == 0) ? 25.0f : 0.0f), 0.0f };
        }
        llama_token_data_array a = { cur.data(), cur.size(), -1, false };
        const auto t0 = std::chrono::steady_clock::now();
        s->iface->apply(s, &a);
        const auto t1 = std::chrono::steady_clock::now();
        int best = 0;
        for (int i = 1; i < n_vocab; ++i) {
            if (cur[i].logit > cur[best].logit) {
                best = i;
            }
        }
        const auto t2 = std::chrono::steady_clock::now();
        s->iface->accept(s, best);
        const auto t3 = std::chrono::steady_clock::now();
        if (step > 0) {   // the first step opens the request and waits for the plan of seq 0
            total_us += std::chrono::duration<double, std::micro>((t1 - t0) + (t3 - t2)).count();
        }
    }
    printf("{\"n_vocab\":%d,\"steps\":%d,\"us_per_step\":%.3f}\n", n_vocab, n_steps, n_steps > 1 ? total_us / (n_steps - 1) : 0.0);
    fflush(stdout);
    s->iface->free(s);
    delete s;
    return 0;
}

int main(int argc, char ** argv) {
    if (argc > 1 && strcmp(argv[1], "bench") == 0) {
        return bench(argc > 2 ? atoi(argv[2]) : 248320, argc > 3 ? atoi(argv[3]) : 200, argc > 4 ? argv[4] : "bench");
    }
    const int n_steps = argc > 1 ? atoi(argv[1]) : 8;
    llama_sampler * s = mip_channel_init(argc > 2 ? argv[2] : "h1");
    if (!s) {
        fprintf(stderr, "no shim (MIP_CHANNEL unset?)\n");
        return 2;
    }
    mip_channel_set_seed(s, 4242);
    const char * topk_env = std::getenv("HARNESS_TOPK");
    const size_t topk = topk_env ? (size_t) atoi(topk_env) : 0;
    const char * draft_env = std::getenv("HARNESS_DRAFT_AT");
    const int draft_at = draft_env ? atoi(draft_env) : -1;
    for (llama_token t : { 1, 2, 3 }) {
        s->iface->accept(s, t);
    }
    const int n_vocab = 64;
    std::vector<llama_token_data> cur(n_vocab);
    for (int step = 0; step < n_steps; ++step) {
        for (int i = 0; i < n_vocab; ++i) {
            cur[i] = { i, i == 50 ? 5.0f : i == 21 ? 3.0f : (i == 30 && step == 2) ? 10.0f : 0.0f, 0.0f };
        }
        llama_token_data_array a = { cur.data(), cur.size(), -1, false };
        s->iface->apply(s, &a);
        auto l = [&](int i) { return std::isinf(cur[i].logit) ? -1e30 : (double) cur[i].logit; };   // -inf is not JSON
        const double l12 = l(12), l21 = l(21), l40 = l(40), l50 = l(50);   // read before the rest of the chain reorders the array
        int best = 0;
        if (topk > 0) {
            rest_of_chain(a, topk);
            best = a.data[a.selected].id;
        } else {
            for (int i = 1; i < n_vocab; ++i) {
                if (cur[i].logit > cur[best].logit) {
                    best = i;
                }
            }
        }
        s->iface->accept(s, best);
        if (step == draft_at) {
            const llama_token draft[] = { 7, 8, 9 };
            mip_channel_note_draft(s, draft, 3, 1);
        }
        printf("{\"step\":%d,\"tok\":%d,\"l12\":%g,\"l21\":%g,\"l40\":%g,\"l50\":%g}\n", step, best, l12, l21, l40, l50);
        fflush(stdout);
    }
    s->iface->free(s);
    delete s;
    return 0;
}
