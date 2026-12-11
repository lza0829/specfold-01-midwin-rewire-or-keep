#include "specfold/spectrum.hpp"
#include <cmath>

namespace specfold {

SpectrumPack to_spectrum(const Signal& x) {
  SpectrumPack sp;
  sp.mag.resize(x.size());
  sp.phase.resize(x.size());
  for (size_t i = 0; i < x.size(); ++i) {
    sp.mag[i] = std::hypot(x[i].re, x[i].im);
    sp.phase[i] = std::atan2(x[i].im, x[i].re);
  }
  return sp;
}

}  // namespace specfold
