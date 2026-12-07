#include <iostream>

int runBench(int argc, char** argv);

// Compile this translation unit for the baseline ISA. No VAMP header is
// included, so the check runs before entering code built for x86-64-v3.
int main(int argc, char** argv) {
#if defined(__x86_64__) && defined(__GNUC__)
  __builtin_cpu_init();
  if (!(__builtin_cpu_supports("avx") && __builtin_cpu_supports("avx2") &&
        __builtin_cpu_supports("bmi") && __builtin_cpu_supports("bmi2") &&
        __builtin_cpu_supports("fma") && __builtin_cpu_supports("f16c") &&
        __builtin_cpu_supports("lzcnt") && __builtin_cpu_supports("movbe") &&
        __builtin_cpu_supports("sse4.1") && __builtin_cpu_supports("sse4.2") &&
        __builtin_cpu_supports("popcnt"))) {
    std::cerr << "VAMP requires an x86-64-v3 CPU (AVX2, BMI2 and related features)\n";
    return 3;
  }
#endif
  return runBench(argc, argv);
}
