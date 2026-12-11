#include "specfold/io_seal.hpp"
#include <fstream>
#include <stdexcept>

namespace specfold {

void save_spectrum_csv(const SpectrumPack& sp, const std::string& path) {
  std::ofstream out(path);
  if (!out) throw std::runtime_error("cannot write spectrum: " + path);
  out << "bin,mag,phase\n";
  out.setf(std::ios::fixed);
  out.precision(12);
  for (size_t i = 0; i < sp.mag.size(); ++i) {
    out << i << "," << sp.mag[i] << "," << sp.phase[i] << "\n";
  }
}

}  // namespace specfold
