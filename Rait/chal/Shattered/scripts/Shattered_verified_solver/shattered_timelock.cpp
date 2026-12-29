#include <gmp.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <fstream>
#include <iostream>
#include <stdexcept>

static constexpr uint64_t EXPECTED = 8589934592ULL;
static constexpr uint64_t INTERVAL = 20000000ULL;

// The checkpoint is updated atomically, so SIGKILL / power loss cannot corrupt
// the last good saved value. The next run automatically resumes.
static void save(const std::string& fn, uint64_t step, const mpz_t x) {
    std::string tmp = fn + ".tmp";
    FILE* fp = fopen(tmp.c_str(), "wb");
    if (!fp) throw std::runtime_error("Cannot open checkpoint");
    fprintf(fp, "%llu\n", (unsigned long long)step);
    mpz_out_str(fp, 16, x);
    fputc('\n',fp);
    if (fclose(fp)) throw std::runtime_error("Failed to save checkpoint");
    if (rename(tmp.c_str(), fn.c_str())) throw std::runtime_error("Cannot rename checkpoint");
}
static uint64_t load(const std::string& fn, mpz_t x) {
    FILE* fp = fopen(fn.c_str(), "rb");
    if (!fp) return 0;
    unsigned long long step = 0;
    if (fscanf(fp, "%llu", &step) != 1 || mpz_inp_str(x,fp,16) == 0) {
        fclose(fp);
        throw std::runtime_error("Invalid checkpoint");
    }
    fclose(fp);
    return static_cast<uint64_t>(step);
}

int main(int argc, char** argv) {
    if(argc < 4 || argc > 5) {
        std::cerr << "usage: shattered_timelock N_hex g_hex checkpoint [target_for_test]\n";
        return 2;
    }
    uint64_t target = argc == 5 ? std::stoull(argv[4]) : EXPECTED;
    mpz_t n,x;
    mpz_inits(n,x,nullptr);
    if (mpz_set_str(n,argv[1],16) != 0 || mpz_set_str(x,argv[2],16) != 0) return 2;
    std::string checkpoint(argv[3]);
    uint64_t start = load(checkpoint,x);
    if (start > target) { std::cerr << "Checkpoint beyond target\n"; return 3; }
    auto clock0 = clock();
    for (uint64_t i=start; i<target; ++i) {
        mpz_mul(x,x,x);
        mpz_mod(x,x,n);
        if ((i+1) % INTERVAL == 0) {
            save(checkpoint,i+1,x);
            double sec = double(clock()-clock0)/CLOCKS_PER_SEC;
            std::cerr << "Completed " << (i+1) << "/" << target
                      << " (" << (i+1-start)/(sec?sec:1) << " modular squares/s)\n";
        }
    }
    save(checkpoint,target,x);
    mpz_out_str(stdout,16,x);
    fputc('\n',stdout);
    mpz_clears(n,x,nullptr);
}
