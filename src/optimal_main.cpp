#include "imp/optimal.hpp"

#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace {

void usage(std::ostream& out) {
  out << "Usage: imp_optimal [--out results/optimal.csv] [--scene] FILE.scene ...\n"
         "Compute 2D reference costs using a visibility graph and Dijkstra.\n"
         "Output: scene_id,c_star; unreachable scenes have cost inf.\n";
}

// Quote identifiers so filenames containing commas or quotes remain valid CSV.
std::string csvField(const std::string& value) {
  if (value.find_first_of(",\"\r\n") == std::string::npos) return value;
  std::string result = "\"";
  for (const char c : value) {
    if (c == '"') result += '"';
    result += c;
  }
  return result + '"';
}

}  // namespace

int main(int argc, char* argv[]) {
  try {
    std::filesystem::path output = "results/optimal.csv";
    std::vector<std::string> paths;
    for (int i = 1; i < argc; ++i) {
      const std::string arg = argv[i];
      if (arg == "--help" || arg == "-h") {
        usage(std::cout);
        return 0;
      }
      if (arg == "--out" || arg == "--scene") {
        if (i + 1 == argc || std::string(argv[i + 1]).rfind("--", 0) == 0) {
          throw std::invalid_argument("Missing value for " + arg);
        }
        if (arg == "--out") output = argv[++i];
        else paths.emplace_back(argv[++i]);
      } else if (!arg.empty() && arg[0] == '-') {
        throw std::invalid_argument("Unknown option: " + arg);
      } else {
        paths.push_back(arg);
      }
    }
    if (paths.empty()) throw std::invalid_argument("Provide at least one 2D scene file");

    // Đọc và tính hết trước khi mở file, tránh xoá kết quả cũ nếu đầu vào sai.
    std::set<std::string> ids;
    std::ostringstream csv;
    csv << "scene_id,c_star\n" << std::setprecision(std::numeric_limits<double>::max_digits10);
    for (const auto& path : paths) {
      if (std::filesystem::absolute(path).lexically_normal() ==
              std::filesystem::absolute(output).lexically_normal() ||
          (std::filesystem::exists(output) && std::filesystem::equivalent(path, output))) {
        throw std::invalid_argument("Output must differ from input scene: " + path);
      }
      const auto scene = imp::Scene<2>::load(path);
      if (!ids.insert(scene.id).second) {
        throw std::invalid_argument("Duplicate scene_id: " + scene.id);
      }
      csv << csvField(scene.id) << ',' << imp::optimalCost2D(scene) << '\n';
    }
    if (output.has_parent_path()) std::filesystem::create_directories(output.parent_path());
    std::ofstream out(output);
    if (!out) throw std::runtime_error("Cannot open output: " + output.string());
    out << csv.str();
    out.close();
    if (!out) throw std::runtime_error("Cannot write output: " + output.string());
    return 0;
  } catch (const std::exception& error) {
    std::cerr << "imp_optimal: " << error.what() << '\n';
    return 1;
  }
}
