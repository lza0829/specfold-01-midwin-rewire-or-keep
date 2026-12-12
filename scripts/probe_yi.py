#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""乙套旁瓣复现脚本。

只做一件事：按当前锁定的半程改窗口径重建参考频箱，逐箱对读旁瓣（排除主峰），
核对 C++ 折演算子写出的 spectrum.csv 旁瓣形态是否与黄金旁瓣一致；并核验
固定窗权对照照常点亮，且改窗落点变化时口径不被临时改换。
"""
from __future__ import annotations

import cmath
import csv
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import specfold_ref as ref  # noqa: E402

FIX = ROOT / "data" / "fixtures"
BUILD = ROOT / "build"
RUNS = ROOT / "data" / "runs"


def read_policy() -> str:
    raw = os.environ.get("SPECFOLD_MIDWIN_POLICY") or (FIX / "midwin_policy.txt").read_text().strip()
    pol = ref.normalize_policy(raw) if raw else "keep"
    return pol if ref.is_valid_policy(pol) else "keep"


def meta_of(case: str) -> dict:
    m: dict[str, str] = {}
    for ln in (FIX / "cases" / case / "meta.txt").read_text().splitlines():
        parts = ln.split()
        if len(parts) >= 2:
            m[parts[0]] = parts[1]
    return m


def load_signal(case: str) -> list[complex]:
    out = []
    for ln in (FIX / "cases" / case / "signal.txt").read_text().splitlines():
        if ln.strip():
            a, b = ln.split()
            out.append(complex(float(a), float(b)))
    return out


def read_csv(path: Path) -> tuple[list[float], list[float]]:
    mag, phase = [], []
    with path.open() as fh:
        for row in csv.DictReader(fh):
            mag.append(float(row["mag"]))
            phase.append(float(row["phase"]))
    return mag, phase


def main() -> int:
    pol = read_policy()
    cases = [ln.split("#", 1)[0].strip()
             for ln in (FIX / "midwin_list.txt").read_text().splitlines()
             if ln.split("#", 1)[0].strip()]
    cap = float((FIX / "err_cap.txt").read_text().strip() or "1e-6")
    binp = BUILD / "normal" / "fft_solve"
    if not binp.exists():
        print("乙套：折演算子未就绪", binp)
        return 2
    RUNS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["SPECFOLD_MIDWIN_POLICY"] = pol
    all_ok = True
    seen_policies: set[str] = set()
    print(f"乙套旁瓣复现：口径={pol}")
    for case in cases:
        out = RUNS / f"yi_{case}"
        proc = subprocess.run([str(binp), str(FIX / "cases" / case), str(out), str(cap)],
                              cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
        for ln in proc.stdout.splitlines():
            if ln.startswith("LINE=半程改窗口径="):
                seen_policies.add(ln.split("=", 1)[1].strip())
        meta = meta_of(case)
        n = len(load_signal(case))
        expect = ref.apply_scale(
            ref.fft_forward(ref.apply_window_switch(
                load_signal(case), meta.get("window", "rect"),
                meta.get("mid_window", "none"), int(meta.get("mid_at", -1)), pol)),
            meta.get("scale", "ones_over_n"))
        exp_mag = [abs(c) for c in expect]
        exp_phase = [cmath.phase(c) for c in expect]
        got_mag, got_phase = read_csv(out / "spectrum.csv")
        side = ref.sidelobe_error(got_mag, got_phase, exp_mag, exp_phase)
        fixed = meta.get("mid_window", "none") in ("none", "")
        ok = side <= cap
        if fixed:
            # 固定窗权对照：常规样条须照常点亮旁瓣绿灯。
            ok = ok and side <= cap
        all_ok = all_ok and ok
        tag = "固定对照" if fixed else f"改窗@{meta.get('mid_at')}"
        print(f"  {case}({tag}): 旁瓣偏差={side:.3e} -> {'pass' if ok else 'fail'}")
    if len(seen_policies) > 1:
        print(f"乙套：改窗落点变化时口径被临时改换：{sorted(seen_policies)}")
        all_ok = False
    print(f"乙套结论：{'吻合' if all_ok else '未吻合'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
