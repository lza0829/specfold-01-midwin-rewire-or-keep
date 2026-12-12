#include "specfold/buffer.hpp"
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace specfold {

Signal load_signal(const std::string& path) {
  std::ifstream in(path);
  if (!in) throw std::runtime_error("cannot open signal: " + path);
  Signal out;
  std::string line;
  while (std::getline(in, line)) {
    if (line.empty() || line[0] == '#') continue;
    std::istringstream ss(line);
    Complex c;
    if (!(ss >> c.re >> c.im)) throw std::runtime_error("bad signal line in " + path);
    out.push_back(c);
  }
  return out;
}

void save_signal(const Signal& s, const std::string& path) {
  std::ofstream out(path);
  if (!out) throw std::runtime_error("cannot write signal: " + path);
  out.setf(std::ios::fixed);
  out.precision(12);
  for (const auto& c : s) out << c.re << " " << c.im << "\n";
}

CaseMeta load_meta(const std::string& path) {
  CaseMeta m;
  std::ifstream in(path);
  if (!in) throw std::runtime_error("cannot open meta: " + path);
  std::string key;
  while (in >> key) {
    if (key == "n") in >> m.n;
    else if (key == "window") in >> m.window;
    else if (key == "scale") in >> m.scale;
    else if (key == "mid_event") in >> m.mid_event;
    else if (key == "dual_lock") in >> m.dual_lock;
    else if (key == "reject_non_pow2") {
      int v = 1;
      in >> v;
      m.reject_non_pow2 = v != 0;
    }
    else if (key == "mid_window") in >> m.mid_window;
    else if (key == "mid_at") in >> m.mid_at;
  }
  return m;
}

}  // namespace specfold
