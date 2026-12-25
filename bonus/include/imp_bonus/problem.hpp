#pragma once

#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>

#include <vamp/collision/factory.hh>
#include <vamp/robots/panda.hh>
#include <vamp/planning/validate.hh>

namespace imp_bonus {

struct PandaProblem {
  vamp::robots::Panda::ConfigurationArray start{}, goal{};
  vamp::collision::Environment<float> environment;
};

template <std::size_t resolution, typename Environment>
bool validPandaMotion(const vamp::robots::Panda::Configuration& from,
                      const vamp::robots::Panda::Configuration& to, const Environment& env) {
  using Robot = vamp::robots::Panda;
  for (auto q : {from.trim(), to.trim()}) {
    Robot::descale_configuration(q);
    if (!(q >= 0.f).all() || !(q <= 1.f).all()) return false;
  }
  return vamp::planning::validate_motion<Robot, vamp::FloatVectorWidth, resolution>(from, to, env);
}

template <std::size_t N>
std::array<float, N> readValues(std::istream& input) {
  std::array<float, N> values{};
  for (auto& value : values) {
    if (!(input >> value) || !std::isfinite(value))
      throw std::runtime_error("expected a finite number");
  }
  return values;
}

inline PandaProblem loadPandaProblem(const std::filesystem::path& path) {
  std::ifstream input(path);
  if (!input) throw std::runtime_error("cannot open " + path.string());
  PandaProblem problem;
  auto& env = problem.environment;
  namespace factory = vamp::collision::factory;
  bool has_start = false, has_goal = false;
  std::size_t line_number = 0;
  for (std::string line; std::getline(input, line);) {
    ++line_number;
    std::istringstream row(line.substr(0, line.find('#')));
    std::string type;
    if (!(row >> type)) continue;
    try {
      if (type == "start" || type == "goal") {
        auto& seen = type == "start" ? has_start : has_goal;
        auto& state = type == "start" ? problem.start : problem.goal;
        if (seen) throw std::runtime_error("duplicate " + type);
        state = readValues<vamp::robots::Panda::dimension>(row);
        seen = true;
      } else if (type == "sphere" || type == "box" || type == "capsule") {
        const auto position = readValues<3>(row);
        if (type == "sphere") {
          const auto [radius] = readValues<1>(row);
          if (radius <= 0) throw std::runtime_error("radius must be positive");
          env.spheres.push_back(factory::sphere::array(position, radius));
        } else {
          const auto orientation = readValues<3>(row);
          if (type == "box") {
            const auto extents = readValues<3>(row);
            for (const auto value : extents)
              if (value <= 0) throw std::runtime_error("half extents must be positive");
            const auto box = factory::cuboid::array(position, orientation, extents);
            (box.axis_3_z == 1.f ? env.z_aligned_cuboids : env.cuboids).push_back(box);
          } else {
            const auto [radius, length] = readValues<2>(row);
            if (radius <= 0 || length <= 0)
              throw std::runtime_error("radius and length must be positive");
            const auto capsule = factory::cylinder::center::array(position, orientation, radius, length);
            (capsule.xv == 0.f && capsule.yv == 0.f ?
                 env.z_aligned_capsules : env.capsules).push_back(capsule);
          }
        }
      } else {
        throw std::runtime_error("unknown record " + type);
      }
      if (row >> type) throw std::runtime_error("unexpected extra field");
    } catch (const std::runtime_error& error) {
      throw std::runtime_error(path.string() + ":" + std::to_string(line_number) + ": " + error.what());
    }
  }
  if (input.bad() || !has_start || !has_goal)
    throw std::runtime_error("cannot read start and goal from " + path.string());
  env.sort();
  return problem;
}

}  // namespace imp_bonus
