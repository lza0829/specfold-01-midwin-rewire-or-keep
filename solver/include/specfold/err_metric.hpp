#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {
SpectrumPack load_spectrum(const std::string& mag_path, const std::string& phase_path);
SolveReport compare_spectrum(const SpectrumPack& got, const SpectrumPack& ref, double err_cap);
}  // namespace specfold
