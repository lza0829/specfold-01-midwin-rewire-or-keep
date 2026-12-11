#include "specfold/normalize.hpp"
#include <cmath>
#include <stdexcept>

namespace specfold {

void apply_scale(Signal& x, const std::string& mode) {
  const double n = static_cast<double>(x.size());
  double s = 1.0;
  if (mode == "ones_over_n") s = 1.0 / n;
  else if (mode == "ones_over_sqrt_n") s = 1.0 / std::sqrt(n);
  else if (mode == "unity") s = 1.0;
  else throw std::runtime_error("unknown scale: " + mode);
  for (auto& c : x) {
    c.re *= s;
    c.im *= s;
  }
}

}  // namespace specfold
