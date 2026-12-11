#include "specfold/batch_gate.hpp"
#include "specfold/buffer.hpp"
#include "specfold/butterfly.hpp"
#include "specfold/dual_book.hpp"
#include "specfold/err_metric.hpp"
#include "specfold/io_seal.hpp"
#include "specfold/mid_event.hpp"
#include "specfold/normalize.hpp"
#include "specfold/spectrum.hpp"
#include "specfold/window.hpp"

#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>

namespace fs = std::filesystem;
using namespace specfold;

static bool is_pow2(int n) { return n > 0 && (n & (n - 1)) == 0; }

static SolveReport run_one(const fs::path& case_dir, const fs::path& out_dir, double err_cap) {
  CaseMeta meta = load_meta((case_dir / "meta.txt").string());
  Signal sig = load_signal((case_dir / "signal.txt").string());
  if (meta.n > 0 && static_cast<int>(sig.size()) != meta.n) {
    throw std::runtime_error("signal length != meta.n");
  }
  if (!is_pow2(static_cast<int>(sig.size()))) {
    if (meta.reject_non_pow2) {
      SolveReport r;
      r.ok = false;
      r.err_cap = err_cap;
      r.summary = "长度不是二的幂，已拒收";
      r.lines.push_back("长度=" + std::to_string(sig.size()));
      return r;
    }
  }

  if (fs::exists(case_dir / "signal_b.txt")) {
    Signal b = load_signal((case_dir / "signal_b.txt").string());
    sig = pick_dual_book(sig, b, meta.dual_lock);
  }

  apply_mid_event(sig, meta.mid_event);
  apply_window(sig, meta.window);
  Signal work = sig;
  radix2_forward(work);
  apply_scale(work, meta.scale);
  SpectrumPack got = to_spectrum(work);

  fs::create_directories(out_dir);
  save_spectrum_csv(got, (out_dir / "spectrum.csv").string());
  save_signal(work, (out_dir / "bins.txt").string());

  SpectrumPack ref = load_spectrum(
      (case_dir / "golden_mag.txt").string(),
      (case_dir / "golden_phase.txt").string());
  return compare_spectrum(got, ref, err_cap);
}

int main(int argc, char** argv) {
  try {
    if (argc < 3) {
      std::cerr << "usage: fft_solve <case_dir> <out_dir> [err_cap]\n";
      return 2;
    }
    const fs::path case_dir = argv[1];
    const fs::path out_dir = argv[2];
    const double err_cap = argc >= 4 ? std::stod(argv[3]) : 1e-6;
    SolveReport rep = run_one(case_dir, out_dir, err_cap);
    std::cout << "OK=" << (rep.ok ? 1 : 0) << "\n";
    std::cout << "MAX_ABS_ERR=" << rep.max_abs_err << "\n";
    std::cout << "ERR_CAP=" << rep.err_cap << "\n";
    std::cout << "SUMMARY=" << rep.summary << "\n";
    for (const auto& line : rep.lines) std::cout << "LINE=" << line << "\n";
    return rep.ok ? 0 : 1;
  } catch (const std::exception& e) {
    std::cerr << "error: " << e.what() << "\n";
    return 3;
  }
}
