#include "specfold/twiddle.hpp"
#include <cmath>

namespace specfold {

Complex twiddle(int k, int n, bool inverse) {
  const double sign = inverse ? 1.0 : -1.0;
  const double ang = sign * 2.0 * 3.14159265358979323846 * static_cast<double>(k) / static_cast<double>(n);
  return Complex{std::cos(ang), std::sin(ang)};
}

}  // namespace specfold
