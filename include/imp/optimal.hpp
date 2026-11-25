#pragma once

#include <algorithm>
#include <cmath>
#include <functional>
#include <queue>
#include <stdexcept>
#include <utility>
#include <vector>

#include "imp/collision_checker.hpp"

namespace imp {

// Chi phí tham chiếu 2D theo thiết kế §I.4.8. Các góc được dịch ra ngoài
// ε để cạnh không chạm vật cản kín; vì vậy kết quả có sai số hình học nhỏ.
inline double optimalCost2D(const Scene<2>& scene) {
  const CollisionChecker<2> checker(scene);
  if (!checker.isValid(scene.start) || !checker.isValid(scene.goal)) return kInf;
  if (checker.isMotionValid(scene.start, scene.goal)) {
    return distance(scene.start, scene.goal);
  }

  // "Kích thước X" được lấy là độ dài cạnh lớn nhất của miền làm việc.
  double epsilon = 1e-6 * (scene.bounds.hi - scene.bounds.lo).maxCoeff();
  if (!(epsilon > 0) || !std::isfinite(epsilon)) {
    throw std::invalid_argument("Cannot compute corner offset from scene bounds");
  }
  // Không để ε lấp mất khe thật: giới hạn bằng 1/4 khoảng cách dương
  // nhỏ nhất giữa các toạ độ biên theo từng trục. Tính cả start/goal để
  // không dịch góc vượt qua một đầu mút nằm rất sát vật cản.
  for (int axis = 0; axis < 2; ++axis) {
    std::vector<double> coordinates{scene.bounds.lo[axis], scene.bounds.hi[axis],
                                    scene.start[axis], scene.goal[axis]};
    for (const auto& box : scene.boxes) {
      coordinates.push_back(box.lo[axis]);
      coordinates.push_back(box.hi[axis]);
    }
    std::sort(coordinates.begin(), coordinates.end());
    for (std::size_t i = 1; i < coordinates.size(); ++i) {
      const long double gap = static_cast<long double>(coordinates[i]) - coordinates[i - 1];
      if (gap > 0) epsilon = std::min(epsilon, static_cast<double>(gap / 4));
    }
  }
  const auto offset = [epsilon](double value, bool upper) {
    const double shifted = value + (upper ? epsilon : -epsilon);
    // Nếu ε nhỏ hơn độ phân giải tại value, vẫn dịch ít nhất một số biểu diễn được.
    return shifted == value ? std::nextafter(value, upper ? kInf : -kInf) : shifted;
  };
  std::vector<State<2>> vertices{scene.start, scene.goal};
  for (const auto& box : scene.boxes) {
    for (int x = 0; x < 2; ++x) {
      for (int y = 0; y < 2; ++y) {
        const State<2> corner{
            offset(x ? box.hi[0] : box.lo[0], x != 0),
            offset(y ? box.hi[1] : box.lo[1], y != 0)};
        // Loại góc ngoài bounds hoặc nằm trong một hộp khác.
        if (checker.isValid(corner)) vertices.push_back(corner);
      }
    }
  }

  using Edge = std::pair<std::size_t, double>;
  std::vector<std::vector<Edge>> graph(vertices.size());
  for (std::size_t i = 0; i < vertices.size(); ++i) {
    for (std::size_t j = i + 1; j < vertices.size(); ++j) {
      if (checker.isMotionValid(vertices[i], vertices[j])) {
        const double cost = distance(vertices[i], vertices[j]);
        graph[i].emplace_back(j, cost);
        graph[j].emplace_back(i, cost);
      }
    }
  }

  // Dijkstra: bỏ qua bản ghi cũ trong hàng đợi khi đã có đường ngắn hơn.
  using Entry = std::pair<double, std::size_t>;
  std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> queue;
  std::vector<double> costs(vertices.size(), kInf);
  costs[0] = 0;
  queue.emplace(0, 0);
  while (!queue.empty()) {
    const auto [cost, i] = queue.top();
    queue.pop();
    if (cost > costs[i]) continue;
    if (i == 1) return cost;
    for (const auto& [j, length] : graph[i]) {
      const double candidate = cost + length;
      if (candidate < costs[j]) {
        costs[j] = candidate;
        queue.emplace(candidate, j);
      }
    }
  }
  return kInf;
}

}  // namespace imp
