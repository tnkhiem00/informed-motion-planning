# AS19 VAMP integration and profiler

VAMP is pinned to source commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (v0.6.4). On x86_64, the binary requires AVX2 and BMI2. `BUILD_BONUS` remains OFF by default.

```bash
cmake -S . -B build-as19 -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=ON -DVAMP_CC_PROFILE=ON
cmake --build build-as19 --target imp_bonus_bench --parallel
mkdir -p results/raw/as19_smoke
build-as19/bonus/imp_bonus_bench --planner vamp_fcit --seed 0 --max-iterations 10000 \
  --run-id 0 --out results/raw/as19_smoke/fcit.csv
```

`imp_bonus_bench` currently uses the Panda cage problem from the upstream C++ example. It runs `vamp_fcit`, `vamp_aorrtc`, or `vamp_rrtc`. With `--out FILE.csv`, it writes one core-format CSV row, `FILE.csv.profile.csv`, and `FILE.csv.meta`; without `--out`, it prints a diagnostic CSV to stdout. The official AS20 `.prob` dataset is a later integration input. The cage output is technical evidence for AS19, not AS16 experimental data.

The `.meta` file is JSON. An existing CSV or sidecar path is rejected before planning. The main CSV is published last as the completion marker. In a profiler OFF build, the core-format `collision_checks` field is blank because the checks were not counted.

Use `-DVAMP_CC_PROFILE=ON` to count and time FK+CC SIMD calls. The default OFF build prints zero `cc_calls` and `cc_ms`. The [patch](patches/0001-profile-fkcc.patch) instruments edge validation and FCIT* sample checks at the pinned VAMP revision. One call is one SIMD batch invocation. The patch also captures the initial AORRTC path before optimization; `best_cost` is that first path, while the diagnostic CSV includes `final_cost` separately.

On x86, seed `N` initializes a deterministic VAMP XORShift stream with keys `N+2` and `N+0x9e3779b97f4a7c15`. On ARM, the harness uses Halton with a seed-dependent skip. The same seed and settings are used for paired ON/OFF runs. The profiler overhead pilot can be repeated with:

```bash
python3 bonus/measure_overhead.py --off build-as19-off/bonus/imp_bonus_bench \
  --on build-as19-on/bonus/imp_bonus_bench --planner vamp_fcit --seeds 10
```

Build the ON and OFF binaries from the same source commit and Release flags. The script reports the ratio of median ON/OFF times over matching seeds; short cage timings are noisy. One 10-seed pilot measured +13.9% for RRTC, +4.2% for FCIT*, and −3.8% for AORRTC. The RRTC result exceeds the design's 10% threshold, so an official AS16 `cc_fraction` requires separate clock-cost calibration and correction, or a validated repeat showing lower overhead. Current CSV values remain raw measurements.

See [SPIKE.md](SPIKE.md) for the current build evidence and remaining work.
