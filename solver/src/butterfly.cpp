#include "specfold/butterfly.hpp"
#include "specfold/bitrev.hpp"
#include "specfold/twiddle.hpp"
#include <stdexcept>

namespace specfold {

static Complex mul(const Complex& a, const Complex& b) {
  return Complex{a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re};
}

void radix2_forward(Signal& x) {
  const int n = static_cast<int>(x.size());
  if (n <= 1) return;
  if ((n & (n - 1)) != 0) {
    throw std::runtime_error("length is not power of two");
  }
  bit_reverse_permute(x);
  for (int len = 2; len <= n; len <<= 1) {
    const int half = len >> 1;
    for (int i = 0; i < n; i += len) {
      for (int j = 0; j < half; ++j) {
        Complex w = twiddle(j, len, false);
        Complex u = x[i + j];
        Complex v = mul(x[i + j + half], w);
        x[i + j] = Complex{u.re + v.re, u.im + v.im};
        x[i + j + half] = Complex{u.re - v.re, u.im - v.im};
      }
    }
  }
}

}  // namespace specfold
