# -*- coding: utf-8 -*-
"""Generate golden spectrum fixtures matching C++ radix-2 path."""
from __future__ import annotations

import cmath
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "data" / "fixtures"


def bitrev_permute(x: list[complex]) -> list[complex]:
    n = len(x)
    bits = n.bit_length() - 1
    y = [0j] * n
    for i in range(n):
        j = int(f"{i:0{bits}b}"[::-1], 2) if bits else 0
        y[j] = x[i]
    return y


def fft_forward(x: list[complex]) -> list[complex]:
    n = len(x)
    a = bitrev_permute(x)
    length = 2
    while length <= n:
        half = length // 2
        for i in range(0, n, length):
            for j in range(half):
                w = cmath.exp(-2j * math.pi * j / length)
                u = a[i + j]
                v = a[i + j + half] * w
                a[i + j] = u + v
                a[i + j + half] = u - v
        length <<= 1
    return a


def apply_window(x: list[complex], mode: str) -> list[complex]:
    n = len(x)
    if mode in ("rect", "none"):
        return x[:]
    out = []
    for i, c in enumerate(x):
        if mode == "hann":
            ww = 0.5 * (1.0 - math.cos(2 * math.pi * i / (n - 1)))
        elif mode == "hamming":
            ww = 0.54 - 0.46 * math.cos(2 * math.pi * i / (n - 1))
        else:
            raise ValueError(mode)
        out.append(c * ww)
    return out


def scale(x: list[complex], mode: str) -> list[complex]:
    n = len(x)
    s = {"ones_over_n": 1 / n, "ones_over_sqrt_n": 1 / math.sqrt(n), "unity": 1.0}[mode]
    return [c * s for c in x]


def write_case(case_dir: Path, signal: list[complex], meta: dict, signal_b=None) -> None:
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "signal.txt").write_text(
        "".join(f"{c.real:.12f} {c.imag:.12f}\n" for c in signal), encoding="utf-8"
    )
    if signal_b is not None:
        (case_dir / "signal_b.txt").write_text(
            "".join(f"{c.real:.12f} {c.imag:.12f}\n" for c in signal_b), encoding="utf-8"
        )
    lines = [
        f"n {meta['n']}",
        f"window {meta['window']}",
        f"scale {meta['scale']}",
        f"mid_event {meta.get('mid_event', 'none')}",
        f"dual_lock {meta.get('dual_lock', 'a')}",
        f"reject_non_pow2 {1 if meta.get('reject_non_pow2', True) else 0}",
    ]
    (case_dir / "meta.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    work = signal[:]
    if signal_b is not None and meta.get("dual_lock") in ("b", "right"):
        work = signal_b[:]
    if meta.get("mid_event") == "wipe":
        work = [0j] * len(work)
    work = scale(fft_forward(apply_window(work, meta["window"])), meta["scale"])
    (case_dir / "golden_mag.txt").write_text(
        "".join(f"{abs(c):.12f}\n" for c in work), encoding="utf-8"
    )
    (case_dir / "golden_phase.txt").write_text(
        "".join(f"{cmath.phase(c):.12f}\n" for c in work), encoding="utf-8"
    )
    (case_dir / "label.txt").write_text(meta.get("label", case_dir.name) + "\n", encoding="utf-8")


def tone(n: int, k: int, amp: float = 1.0) -> list[complex]:
    return [amp * cmath.exp(2j * math.pi * k * i / n) for i in range(n)]


def main() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    (FIX / "err_cap.txt").write_text("0.000001\n", encoding="utf-8")
    (FIX / "batch_mode.txt").write_text("all_must_pass\n", encoding="utf-8")
    catalog: list[str] = []
    cases = [
        ("tone8_k1", tone(8, 1), {"n": 8, "window": "rect", "scale": "ones_over_n", "label": "八拍单音"}),
        ("tone16_k3", tone(16, 3), {"n": 16, "window": "rect", "scale": "ones_over_n", "label": "十六拍单音"}),
        ("tone32_k5", tone(32, 5), {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "三十二拍单音"}),
        (
            "dual16",
            [tone(16, 2)[i] + 0.5 * tone(16, 5)[i] for i in range(16)],
            {"n": 16, "window": "rect", "scale": "ones_over_n", "label": "双音叠合"},
        ),
        ("impulse32", [1 + 0j] + [0j] * 31, {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "冲激样条"}),
        ("hann16_k2", tone(16, 2), {"n": 16, "window": "hann", "scale": "ones_over_n", "label": "汉窗单音"}),
        ("hamming16_k2", tone(16, 2), {"n": 16, "window": "hamming", "scale": "ones_over_n", "label": "海明窗单音"}),
        ("sqrt_scale16", tone(16, 1), {"n": 16, "window": "rect", "scale": "ones_over_sqrt_n", "label": "平方根尺度"}),
        (
            "chirp32",
            [cmath.exp(2j * math.pi * (0.15 * i + 0.01 * i * i) / 32) for i in range(32)],
            {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "线性扫频"},
        ),
        ("unity8", tone(8, 1), {"n": 8, "window": "rect", "scale": "unity", "label": "不归一尺度"}),
        (
            "dual_slot16",
            tone(16, 1),
            {"n": 16, "window": "rect", "scale": "ones_over_n", "dual_lock": "a", "label": "双槽听甲"},
            tone(16, 4),
        ),
        (
            "dual_slot16_b",
            tone(16, 1),
            {"n": 16, "window": "rect", "scale": "ones_over_n", "dual_lock": "b", "label": "双槽听乙"},
            tone(16, 4),
        ),
        (
            "wipe_hold16",
            tone(16, 2),
            {"n": 16, "window": "rect", "scale": "ones_over_n", "mid_event": "hold", "label": "中途保留"},
        ),
        (
            "noise_floor32",
            [0.01 * cmath.exp(2j * math.pi * i / 7) for i in range(32)],
            {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "低幅扰动"},
        ),
        ("long64_k7", tone(64, 7), {"n": 64, "window": "rect", "scale": "ones_over_n", "label": "六十四拍单音"}),
        ("long64_hann_k9", tone(64, 9), {"n": 64, "window": "hann", "scale": "ones_over_n", "label": "六十四拍汉窗"}),
        (
            "two_tone32",
            [tone(32, 3)[i] + 0.35 * tone(32, 11)[i] for i in range(32)],
            {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "高低双音"},
        ),
        ("dc8", [0.75 + 0j] * 8, {"n": 8, "window": "rect", "scale": "ones_over_n", "label": "直流样条"}),
        ("nyquist16", tone(16, 8), {"n": 16, "window": "rect", "scale": "ones_over_n", "label": "折返箱音"}),
        ("batch_a", tone(16, 1), {"n": 16, "window": "rect", "scale": "ones_over_n", "label": "成批甲"}),
        ("batch_b", tone(16, 3), {"n": 16, "window": "rect", "scale": "ones_over_n", "label": "成批乙"}),
        ("batch_c", tone(32, 4), {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "成批丙"}),
        (
            "pad_reject_meta",
            tone(16, 1),
            {"n": 16, "window": "rect", "scale": "ones_over_n", "reject_non_pow2": True, "label": "长度拒收基线"},
        ),
        (
            "phase_dense32",
            [cmath.exp(2j * math.pi * (3 * i + 0.25) / 32) for i in range(32)],
            {"n": 32, "window": "rect", "scale": "ones_over_n", "label": "相位密样"},
        ),
    ]
    for item in cases:
        if len(item) == 4:
            name, sig, meta, sig_b = item
            write_case(FIX / "cases" / name, sig, meta, sig_b)
        else:
            name, sig, meta = item
            write_case(FIX / "cases" / name, sig, meta)
        catalog.append(name)
    (FIX / "catalog.txt").write_text("\n".join(catalog) + "\n", encoding="utf-8")
    (FIX / "default_case.txt").write_text("tone16_k3\n", encoding="utf-8")
    (FIX / "dual_case.txt").write_text("dual_slot16\n", encoding="utf-8")
    (FIX / "batch_list.txt").write_text("batch_a\nbatch_b\nbatch_c\n", encoding="utf-8")
    print("wrote", len(catalog), "cases")


if __name__ == "__main__":
    main()
