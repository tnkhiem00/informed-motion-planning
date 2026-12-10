#include <iostream>

#include <imp_bonus/problem.hpp>
#include <vamp/planning/validate.hh>

int main(int argc, char** argv) {
  if (argc != 2) {
    std::cerr << "Usage: imp_check_panda_problem FILE.prob\n";
    return 2;
  }
  try {
    using Robot = vamp::robots::Panda;
    constexpr auto rake = vamp::FloatVectorWidth;
    const auto problem = imp_bonus::loadPandaProblem(argv[1]);
    const vamp::collision::Environment<vamp::FloatVector<rake>> env(problem.environment);
    const Robot::Configuration start(problem.start), goal(problem.goal);
    auto valid = [&](const auto& from, const auto& to) {
      for (auto configuration : {from.trim(), to.trim()}) {
        Robot::descale_configuration(configuration);
        if (!(configuration >= 0.f).all() || !(configuration <= 1.f).all()) return false;
      }
      return vamp::planning::validate_motion<Robot, rake, 1>(from, to, env);
    };
    std::cout << valid(start, start) << ' ' << valid(goal, goal) << ' ' << valid(start, goal) << '\n';
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
