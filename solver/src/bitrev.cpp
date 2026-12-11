#include "specfold/bitrev.hpp"

namespace specfold {

int reverse_bits(int value, int bits) {
  int out = 0;
  for (int i = 0; i < bits; ++i) {
    out = (out << 1) | (value & 1);
    value >>= 1;
  }
  return out;
}

void bit_reverse_permute(Signal& x) {
  const int n = static_cast<int>(x.size());
  int bits = 0;
  for (int t = n; t > 1; t >>= 1) ++bits;
  for (int i = 0; i < n; ++i) {
    int j = reverse_bits(i, bits);
    if (j > i) {
      Complex tmp = x[i];
      x[i] = x[j];
      x[j] = tmp;
    }
  }
}

}  // namespace specfold
