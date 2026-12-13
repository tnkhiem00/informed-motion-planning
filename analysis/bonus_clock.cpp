#include <algorithm>
#include <array>
#include <chrono>
#include <iostream>

int main() {
  using Clock = std::chrono::steady_clock;
  std::array<long long, 100001> samples{};
  for (auto& sample : samples) {
    const auto before = Clock::now();
    const auto after = Clock::now();
    sample = std::chrono::duration_cast<std::chrono::nanoseconds>(after - before).count();
  }
  const auto median = samples.begin() + samples.size() / 2;
  std::nth_element(samples.begin(), median, samples.end());
  std::cout << *median << '\n';
}
