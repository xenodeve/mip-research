// Build (no GPU, no llama-server): a tree with llama.cpp 1deefcca3's include/, ggml/include/, common/log.h and vendor/nlohmann/, plus
// common/mip-channel.{h,cpp} taken from mip-channel.patch; then, in a VS x64 prompt from that tree:
//   cl /std:c++17 /EHsc /O2 /I include /I ggml\include /I common /I vendor shim-harness.cpp common\mip-channel.cpp ws2_32.lib
// Run by tools/test_mip_shim_harness.py (MIP_SHIM_HARNESS=<the exe>).
// The MIP shim outside llama-server: its own translation unit (common/mip-channel.cpp) linked with stubs of llama_sampler_init and the
// log, driven the way common_sampler drives the head of a chain: the prompt through accept, then per step apply on the whole vocabulary
// in id order, a greedy pick, accept. Fake vocabulary of 64 ids: logit 5 for id 50, 3 for id 21, 0 otherwise; at step 2, id 30 gets 10.
// Prints one line per step: the picked id and the logits the shim left for ids 12, 21, 40, 50.
#include "llama.h"
#include "log.h"
#include "mip-channel.h"

#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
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

int main(int argc, char ** argv) {
    const int n_steps = argc > 1 ? atoi(argv[1]) : 8;
    llama_sampler * s = mip_channel_init(argc > 2 ? argv[2] : "h1");
    if (!s) {
        fprintf(stderr, "no shim (MIP_CHANNEL unset?)\n");
        return 2;
    }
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
        int best = 0;
        for (int i = 1; i < n_vocab; ++i) {
            if (cur[i].logit > cur[best].logit) {
                best = i;
            }
        }
        s->iface->accept(s, best);
        auto l = [&](int i) { return std::isinf(cur[i].logit) ? -1e30 : (double) cur[i].logit; };   // -inf is not JSON
        printf("{\"step\":%d,\"tok\":%d,\"l12\":%g,\"l21\":%g,\"l40\":%g,\"l50\":%g}\n", step, best, l(12), l(21), l(40), l(50));
        fflush(stdout);
    }
    s->iface->free(s);
    delete s;
    return 0;
}
