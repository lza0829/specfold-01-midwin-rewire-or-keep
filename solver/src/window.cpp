#include "specfold/window.hpp"
#include <cmath>
#include <stdexcept>

namespace specfold {

void apply_window(Signal& x, const std::string& mode) {
  const int n = static_cast<int>(x.size());
  if (mode == "rect" || mode == "none") return;
  if (mode == "hann") {
    for (int i = 0; i < n; ++i) {
      const double w = 0.5 * (1.0 - std::cos(2.0 * 3.14159265358979323846 * i / (n - 1)));
      x[i].re *= w;
      x[i].im *= w;
    }
    return;
  }
  if (mode == "hamming") {
    for (int i = 0; i < n; ++i) {
      const double w = 0.54 - 0.46 * std::cos(2.0 * 3.14159265358979323846 * i / (n - 1));
      x[i].re *= w;
      x[i].im *= w;
    }
    return;
  }
  throw std::runtime_error("unknown window: " + mode);
}

}  // namespace specfold
