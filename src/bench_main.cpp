#include "imp/bench_run.hpp"
#include "imp/ompl_rrtconnect.hpp"
#include "imp/rrt_star_bench.hpp"

#include <charconv>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <set>
#include <string>
#include <string_view>
#include <type_traits>

namespace {
using namespace imp::bench;

void usage(std::ostream& out) {
  out << R"(Usage: imp_bench --planner ID --scene FILE --seed N --run-id N --out FILE.csv [options]
Run one planner on one 2D, 3D or 4D scene. The CSV and adjacent .meta describe one run.

Required:
  --planner ID              rrt_star, informed_rrt_star or ompl_rrtconnect
  --scene FILE              Input .scene file
  --seed N                  Unsigned 32-bit seed, including 0
  --run-id N                Unsigned 64-bit run ID, including 0
  --out FILE.csv            Destination for a new CSV

Stop at the first active budget (at least one required, each disabled if omitted):
  --time-ms X               Positive planning time in ms, required for OMPL
  --max-iterations N        Positive iteration limit (RRT* planners only)
  --max-collision-checks N  Positive validation call limit (RRT* planners only)

Common options:
  --log-interval-ms X       Positive logging interval in ms (default 20)
  --eta X                   Positive steering step or OMPL range (default 1)
  --clearance-step X        Positive path sampling step (default eta/10)

RRT* planners only:
  --gamma-factor X          Positive radius multiplier (default 1.1)
  --goal-bias X             Goal sampling probability in [0,1] (default 0.05)
  --no-rewire               Disable rewiring (enabled by default)
  --dump-tree FILE          Write tree events for a demo run (disabled by default)

  --help                    Show this help when used alone

Exit codes: 0 completed or help, 1 I/O or execution error, 2 invalid input,
            3 recognized planner with no linked backend for the scene dimension
)";
}

PlannerId plannerId(std::string_view value) {
  if (value == "rrt_star") return PlannerId::rrt_star;
  if (value == "informed_rrt_star") return PlannerId::informed_rrt_star;
  if (value == "ompl_rrtconnect") return PlannerId::ompl_rrtconnect;
  throw InvalidBenchmarkInput("Unknown planner: " + std::string(value));
}

template <class T>
T number(std::string_view option, std::string_view value) {
  T result{};
  const auto end = value.data() + value.size();
  const auto parsed = std::from_chars(value.data(), end, result);
  if (parsed.ec != std::errc{} || parsed.ptr != end)
    throw InvalidBenchmarkInput("Invalid value for " + std::string(option) + ": " + std::string(value));
  if constexpr (std::is_floating_point_v<T>) {
    if (!std::isfinite(result))
      throw InvalidBenchmarkInput("Expected a finite value for " + std::string(option));
  }
  return result;
}

BenchConfig parseArguments(int argc, char* argv[]) {
  BenchConfig c{};
  auto& o = c.options;
  o.eta = 1.0;
  o.log_interval_ms = 20;
  o.gamma_factor = 1.1;
  o.goal_bias = 0.05;
  o.rewire = true;

  std::set<std::string_view> seen;
  for (int i = 1; i < argc; ++i) {
    const std::string_view flag = argv[i];
    if (!seen.insert(flag).second)
      throw InvalidBenchmarkInput("Duplicate argument: " + std::string(flag));
    auto value = [&]() -> std::string_view {
      if (i + 1 >= argc || argv[i + 1][0] == '\0' || std::string_view(argv[i + 1]).substr(0, 2) == "--")
        throw InvalidBenchmarkInput("Missing value for " + std::string(flag));
      return argv[++i];
    };
    if (flag == "--planner") o.planner = plannerId(value());
    else if (flag == "--scene") c.scene_file = value();
    else if (flag == "--out") c.csv_file = value();
    else if (flag == "--seed") c.seed = number<std::uint32_t>(flag, value());
    else if (flag == "--run-id") c.run_id = number<std::uint64_t>(flag, value());
    else if (flag == "--time-ms") o.limits.time_ms = number<double>(flag, value());
    else if (flag == "--max-iterations") o.limits.iterations = number<std::uint64_t>(flag, value());
    else if (flag == "--max-collision-checks") o.limits.collision_checks = number<std::uint64_t>(flag, value());
    else if (flag == "--log-interval-ms") o.log_interval_ms = number<double>(flag, value());
    else if (flag == "--eta") o.eta = number<double>(flag, value());
    else if (flag == "--clearance-step") o.clearance_step = number<double>(flag, value());
    else if (flag == "--gamma-factor") o.gamma_factor = number<double>(flag, value());
    else if (flag == "--goal-bias") o.goal_bias = number<double>(flag, value());
    else if (flag == "--dump-tree") c.dump_file = value();
    else if (flag == "--no-rewire") o.rewire = false;
    else if (flag == "--help") throw InvalidBenchmarkInput("Use --help alone");
    else throw InvalidBenchmarkInput("Unknown argument: " + std::string(flag));
  }

  for (auto flag : {"--planner", "--scene", "--seed", "--run-id", "--out"}) {
    if (!seen.count(flag)) throw InvalidBenchmarkInput("Missing required argument: " + std::string(flag));
  }
  if (!seen.count("--clearance-step")) o.clearance_step = o.eta / 10.0;
  if (o.planner == PlannerId::ompl_rrtconnect) {
    for (auto flag : {"--max-iterations", "--max-collision-checks", "--gamma-factor",
                      "--goal-bias", "--no-rewire", "--dump-tree"}) {
      if (seen.count(flag)) throw InvalidBenchmarkInput(std::string(flag) + " does not apply to ompl_rrtconnect");
    }
  }
  return c;
}

template <int D>
ExecutePlanner<D> selectBackend(PlannerId id) {
  if (id == PlannerId::rrt_star || id == PlannerId::informed_rrt_star)
    return imp::bench::executeRRTStar<D>;
  if (id == PlannerId::ompl_rrtconnect) return executeOmplRRTConnect<D>;
  return nullptr;
}

// AS01 uses SceneError for both I/O and scene format diagnostics
int sceneExitCode(const std::filesystem::path& file, const imp::SceneError& error) {
  const std::string path = file.string();
  const std::string_view message = error.what();
  if (message == "cannot open scene file '" + path + "'" || message == path + ": read error")
    return 1;
  std::error_code ec;
  if (std::filesystem::is_directory(file, ec)) return 1;
  // AS01 also reports missing dim if the initial scan ended with a read error
  if (message == path + ": missing 'dim'" && std::filesystem::is_regular_file(file, ec)) {
    std::ifstream probe(file);
    if (!probe || probe.ignore(std::numeric_limits<std::streamsize>::max()).bad()) return 1;
  }
  return 2;
}
}  // namespace

int main(int argc, char* argv[]) {
  if (argc == 2 && std::string_view(argv[1]) == "--help") {
    usage(std::cout);
    if (!std::cout.flush()) {
      std::cerr << "imp_bench: unable to write help output\n";
      return 1;
    }
    return 0;
  }

  try {
    const auto config = parseArguments(argc, argv);
    const Backends backends{selectBackend<2>, selectBackend<3>, selectBackend<4>};
    try {
      runBenchmark(config, backends);
    } catch (const imp::SceneError& e) {
      const int code = sceneExitCode(config.scene_file, e);
      if (code == 1) std::cerr << "imp_bench: scene I/O error: " << config.scene_file << '\n';
      else std::cerr << "imp_bench: " << e.what() << '\n';
      return code;
    }
    return 0;
  } catch (const BackendUnavailable& e) {
    std::cerr << "imp_bench: " << e.what() << '\n';
    return 3;
  } catch (const InvalidBenchmarkInput& e) {
    std::cerr << "imp_bench: " << e.what() << '\n';
    return 2;
  } catch (const std::exception& e) {
    std::cerr << "imp_bench: " << e.what() << '\n';
    return 1;
  }
}
