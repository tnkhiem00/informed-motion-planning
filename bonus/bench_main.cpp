#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <system_error>
#include <vector>

#include <vamp/collision/factory.hh>
#include <vamp/planning/aorrtc.hh>
#include <vamp/planning/fcit.hh>
#include <vamp/planning/rrtc.hh>
#include <vamp/random/xorshift.hh>
#include <vamp/robots/panda.hh>
#include <imp_bonus/profile.hpp>
#include <imp_bonus/problem.hpp>

namespace {
struct OutputError : std::runtime_error {
  using std::runtime_error::runtime_error;
};

using Robot = vamp::robots::Panda;
constexpr std::size_t rake = vamp::FloatVectorWidth;
using Environment = vamp::collision::Environment<vamp::FloatVector<rake>>;

// Default fixture for the upstream cage smoke test
Environment cage() {
  vamp::collision::Environment<float> input;
  constexpr std::array<std::array<float, 3>, 13> centers{{
      {0.55f, 0, 0.25f}, {0.35f, 0.35f, 0.25f}, {0, 0.55f, 0.25f},
      {-0.55f, 0, 0.25f}, {-0.35f, -0.35f, 0.25f}, {0, -0.55f, 0.25f},
      {0.35f, -0.35f, 0.25f}, {0.35f, 0.35f, 0.8f}, {0, 0.55f, 0.8f},
      {-0.35f, 0.35f, 0.8f}, {-0.55f, 0, 0.8f}, {-0.35f, -0.35f, 0.8f},
      {0.35f, -0.35f, 0.8f}}};
  for (const auto& center : centers)
    input.spheres.emplace_back(vamp::collision::factory::sphere::array(center, 0.2f));
  input.sort();
  return Environment(input);
}

void usage() {
  std::cout << "Usage: imp_bonus_bench --planner vamp_fcit|vamp_aorrtc|vamp_rrtc "
               "--seed N [--max-iterations N] [--max-samples N] [--run-id N] [--out FILE.csv]\n"
               "[--problem FILE.prob] [--check-path]\n";
}

void publish(const std::filesystem::path& path, const std::string& content) {
  const auto temporary = path.string() + ".tmp";
  try {
    {
      std::ofstream file(temporary, std::ios::binary | std::ios::trunc);
      if (!file) throw OutputError("Cannot open " + temporary);
      file << content;
      file.flush();
      if (!file) throw OutputError("Cannot write " + temporary);
    }
    std::filesystem::rename(temporary, path);
  } catch (const std::exception& error) {
    std::error_code ignored;
    std::filesystem::remove(temporary, ignored);
    throw OutputError("Cannot publish " + path.string() + ": " + error.what());
  }
}

std::uint64_t unsignedValue(const std::string& value, const std::string& flag) {
  if (value.empty() || value[0] == '-' || value[0] == '+')
    throw std::invalid_argument("Invalid non-negative integer for " + flag);
  std::size_t consumed = 0;
  const auto parsed = std::stoull(value, &consumed);
  if (consumed != value.size()) throw std::invalid_argument("Invalid integer for " + flag);
  return parsed;
}
}  // namespace

int runBench(int argc, char** argv) {
  std::string planner;
  std::uint32_t seed = 0;
  std::size_t max_iterations = 5000;
  std::size_t max_samples = 100000;
  std::uint64_t run_id = 0;
  std::string output;
  std::filesystem::path problem_file;
  bool check_path = false;
  bool seed_seen = false;
  bool output_seen = false;
  try {
    for (int i = 1; i < argc; ++i) {
      const std::string flag = argv[i];
      if (flag == "--help") { usage(); return 0; }
      if (flag == "--check-path") { check_path = true; continue; }
      if (++i >= argc) throw std::invalid_argument("Missing value for " + flag);
      const std::string value = argv[i];
      if (flag == "--planner") planner = value;
      else if (flag == "--problem") problem_file = value;
      else if (flag == "--seed") {
        const auto parsed = unsignedValue(value, flag);
        if (parsed > std::numeric_limits<std::uint32_t>::max())
          throw std::out_of_range("seed exceeds uint32 range");
        seed = static_cast<std::uint32_t>(parsed);
        seed_seen = true;
      }
      else if (flag == "--max-iterations") max_iterations = unsignedValue(value, flag);
      else if (flag == "--max-samples") max_samples = unsignedValue(value, flag);
      else if (flag == "--run-id") run_id = unsignedValue(value, flag);
      else if (flag == "--out") { output = value; output_seen = true; }
      else throw std::invalid_argument("Unknown option: " + flag);
    }
    if (!seed_seen || max_iterations == 0 || max_samples < 2 ||
        (planner != "vamp_fcit" && planner != "vamp_aorrtc" && planner != "vamp_rrtc")) {
      usage(); return 2;
    }
    if (output_seen && output.empty())
      throw std::invalid_argument("--out requires a non-empty file path");
    if (!output.empty() &&
        (std::filesystem::exists(output) || std::filesystem::exists(output + ".profile.csv") ||
         std::filesystem::exists(output + ".meta")))
      throw std::invalid_argument("Output or sidecar already exists: " + output);
    imp_bonus::PandaProblem problem;
    std::string id = "upstream_panda_cage";
    if (problem_file.empty()) {
      problem.start = {0, -0.785f, 0, -2.356f, 0, 1.571f, 0.785f};
      problem.goal = {2.35f, 1, 0, -0.8f, 0, 2.5f, 0.785f};
    } else {
      id = problem_file.stem().string();
      if (id.empty() || id.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-") != std::string::npos)
        throw std::invalid_argument("Invalid problem ID: " + id);
      problem = imp_bonus::loadPandaProblem(problem_file);
    }
    const Robot::Configuration start(problem.start), goal(problem.goal);
    const auto env = problem_file.empty() ? cage() : Environment(problem.environment);
    using Path = vamp::planning::Path<Robot>;
    static Path initial_path;
    if (check_path && planner == "vamp_aorrtc")
      imp_bonus::profile::captureFirstPath<Path> = [](const Path& path) { initial_path = path; };
    vamp::rng::RNG<Robot>::Ptr rng = std::make_shared<vamp::rng::XORShift<Robot>>(
        static_cast<std::uint64_t>(seed) + 2, static_cast<std::uint64_t>(seed) + 0x9e3779b97f4a7c15ULL);
    rng->dist.rng.seed(seed);

    imp_bonus::profile::reset();
    vamp::planning::PlanningResult<Robot> result;
    if (planner == "vamp_rrtc") {
      vamp::planning::RRTCSettings settings;
      settings.max_iterations = max_iterations;
      settings.max_samples = max_samples;
      result = vamp::planning::RRTC<Robot, rake, Robot::resolution>::solve(start, goal, env, settings, rng);
    } else if (planner == "vamp_aorrtc") {
      vamp::planning::AORRTCSettings settings;
      settings.max_iterations = max_iterations;
      settings.max_samples = max_samples;
      settings.simplify_intermediate = false;
      settings.optimize = true;
      result = vamp::planning::AORRTC<Robot, rake, Robot::resolution>::solve(start, goal, env, settings, rng);
    } else {
      vamp::planning::RoadmapSettings<vamp::planning::FCITStarNeighborParams> settings(
          vamp::planning::FCITStarNeighborParams(Robot::dimension, Robot::space_measure()));
      settings.max_iterations = max_iterations;
      settings.max_samples = max_samples;
      settings.optimize = false;
      result = vamp::planning::FCIT<Robot, rake, Robot::resolution>::solve(start, goal, env, settings, rng);
    }
    const float final_cost = result.path.cost();
    const bool solved = result.path.size() >= 2 && std::isfinite(final_cost);
    const bool is_aorrtc = planner == "vamp_aorrtc";
    if (solved && is_aorrtc && !imp_bonus::profile::counters.has_first_solution)
      throw std::runtime_error("AORRTC solved without first-solution snapshot");
    const double first_ms = is_aorrtc ? imp_bonus::profile::counters.first_solution_nanoseconds / 1e6
                                      : result.nanoseconds / 1e6;
    const float first_cost = is_aorrtc ? imp_bonus::profile::counters.first_solution_cost
                                        : final_cost;
    if (solved && !std::isfinite(first_cost))
      throw std::runtime_error("Solved path has non-finite first cost");
    const std::size_t first_iterations = is_aorrtc ? imp_bonus::profile::counters.first_solution_iterations
                                                   : result.iterations;
    const std::uint64_t first_calls = is_aorrtc ? imp_bonus::profile::counters.first_solution_calls
                                                : imp_bonus::profile::counters.calls;
    const std::uint64_t first_cc_nanoseconds = is_aorrtc
        ? imp_bonus::profile::counters.first_solution_cc_nanoseconds
        : imp_bonus::profile::counters.nanoseconds;
    const std::size_t csv_iterations = solved ? first_iterations : result.iterations;
    const std::uint64_t csv_calls = solved ? first_calls : imp_bonus::profile::counters.calls;
    if (check_path) {
      if (!solved) throw std::runtime_error("Path check requires a solution");
      const auto planning_counters = imp_bonus::profile::counters;
      auto validate = [&](const Path& path) {
        if (path.size() < 2 || path.front().distance(start) > 1e-5f ||
            path.back().distance(goal) > 1e-5f)
          throw std::runtime_error("Path endpoints differ from the problem");
        for (std::size_t i = 0; i < path.size(); ++i) {
          if (!imp_bonus::validPandaMotion<Robot::resolution>(path[i == 0 ? 0 : i - 1], path[i], env))
            throw std::runtime_error("Invalid configuration or path edge");
        }
      };
      validate(result.path);
      if (is_aorrtc) validate(initial_path);
      imp_bonus::profile::counters = planning_counters;
    }
    std::ostringstream smoke;
    smoke << "planner,problem_id,dim,seed,iter,total_ms,first_solution_ms,best_cost,final_cost,cc_ms,cc_calls,cc_fraction\n";
    smoke << planner << ',' << id << ",7," << seed << ',' << result.iterations << ','
          << std::fixed << std::setprecision(6) << result.nanoseconds / 1e6 << ',';
    if (solved) smoke << first_ms;
    smoke << ',' << first_cost << ',' << final_cost << ','
              << imp_bonus::profile::counters.nanoseconds / 1e6 << ','
              << imp_bonus::profile::counters.calls << ','
              << (result.nanoseconds ? static_cast<double>(imp_bonus::profile::counters.nanoseconds) /
                                           static_cast<double>(result.nanoseconds) : 0.0) << '\n';
    if (output.empty()) {
      std::cout << smoke.str();
    } else {
      std::ostringstream csv, profile, meta;
      csv << "planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb\n";
      csv << std::fixed << std::setprecision(6);
      profile << std::fixed << std::setprecision(6);
      meta << std::fixed << std::setprecision(6);
      csv << planner << ',' << id << ",7," << seed << ',' << run_id << ','
          << csv_iterations << ',' << (solved ? first_ms : result.nanoseconds / 1e6) << ',' << first_cost
          << ",,,";
#if defined(VAMP_CC_PROFILE) && VAMP_CC_PROFILE
      csv << csv_calls;
#endif
      csv << ",,\n";
      profile << "planner,problem_id,seed,total_ms,cc_ms,cc_calls,cc_fraction\n";
      profile << planner << ',' << id << ',' << seed << ',' << result.nanoseconds / 1e6
              << ',' << imp_bonus::profile::counters.nanoseconds / 1e6 << ','
              << imp_bonus::profile::counters.calls << ','
              << (result.nanoseconds ? static_cast<double>(imp_bonus::profile::counters.nanoseconds) /
                                           static_cast<double>(result.nanoseconds) : 0.0) << '\n';
      meta << "{\n  \"vamp_commit\": \"8fd768f9974a185a8aa2b4f370e595a8c3ca13cf\",\n"
           << "  \"problem\": \"" << id << "\",\n  \"planner\": \"" << planner
           << "\",\n  \"seed\": " << seed << ",\n  \"run_id\": " << run_id
           << ",\n  \"max_iterations\": " << max_iterations
           << ",\n  \"max_samples\": " << max_samples
#if defined(VAMP_CC_PROFILE) && VAMP_CC_PROFILE
           << ",\n  \"profile_enabled\": true"
#else
           << ",\n  \"profile_enabled\": false"
#endif
           << ",\n  \"first_solution_ms\": ";
      if (solved) meta << first_ms;
      else meta << "null";
      meta << ",\n  \"first_solution_iter\": ";
      if (solved) meta << first_iterations;
      else meta << "null";
      meta << ",\n  \"first_cc_calls\": ";
      if (solved) meta << first_calls;
      else meta << "null";
      meta << ",\n  \"first_cc_ms\": ";
      if (solved) meta << first_cc_nanoseconds / 1e6;
      else meta << "null";
      meta << ",\n  \"final_elapsed_ms\": " << result.nanoseconds / 1e6
           << ",\n  \"final_iterations\": " << result.iterations
           << ",\n  \"final_cost\": ";
      if (solved) meta << final_cost;
      else meta << "null";
      meta << "\n}\n";
      publish(output + ".profile.csv", profile.str());
      publish(output + ".meta", meta.str());
      // Core batch scripts treat the CSV as the completion marker.
      publish(output, csv.str());
    }
    return 0;
  } catch (const OutputError& error) {
    std::cerr << error.what() << '\n';
    return 1;
  } catch (const std::filesystem::filesystem_error& error) {
    std::cerr << error.what() << '\n';
    return 1;
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 2;
  }
}
