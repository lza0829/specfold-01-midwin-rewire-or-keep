#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""甲套窗权复现脚本。

对四档半程改窗场景 + 固定窗权对照，用当前锁定的半程改窗口径独立重算窗权与频箱，
核对 C++ 折演算子写出的 spectrum.csv 是否等于本轮重算结果（口径复现），并核验：
  - 固定窗权对照的旁瓣照常点亮；
  - 四分之一处与二分之一处的过关状态成对互斥（翻转口径时成对互换）；
  - 全程只用一套口径，不随改窗落点临时改换。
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


def load_col(path: Path) -> list[float]:
    return [float(x) for x in path.read_text().split() if x.strip()]


def read_csv(path: Path) -> tuple[list[float], list[float]]:
    mag, phase = [], []
    with path.open() as fh:
        for row in csv.DictReader(fh):
            mag.append(float(row["mag"]))
            phase.append(float(row["phase"]))
    return mag, phase


def run_case(case: str, pol: str, cap: float, binp: Path, tag: str) -> dict:
    out = RUNS / f"{tag}_{case}"
    env = dict(os.environ)
    env["SPECFOLD_MIDWIN_POLICY"] = pol
    proc = subprocess.run([str(binp), str(FIX / "cases" / case), str(out), str(cap)],
                          cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    return {"out": out, "stdout": proc.stdout}


def main() -> int:
    pol = read_policy()
    cases = [ln.split("#", 1)[0].strip()
             for ln in (FIX / "midwin_list.txt").read_text().splitlines()
             if ln.split("#", 1)[0].strip()]
    cap = float((FIX / "err_cap.txt").read_text().strip() or "1e-6")
    binp = BUILD / "normal" / "fft_solve"
    if not binp.exists():
        print("甲套：折演算子未就绪", binp)
        return 2
    RUNS.mkdir(parents=True, exist_ok=True)
    print(f"甲套窗权复现：口径={pol}")
    all_ok = True
    gold_pass: dict[str, bool] = {}
    used_policies: set[str] = set()
    for case in cases:
        run = run_case(case, pol, cap, binp, "jia")
        out = run["out"]
        for ln in run["stdout"].splitlines():
            if ln.startswith("LINE=半程改窗口径="):
                used_policies.add(ln.split("=", 1)[1].strip())
        meta = meta_of(case)
        sig = load_signal(case)
        expect = ref.apply_scale(
            ref.fft_forward(ref.apply_window_switch(
                sig, meta.get("window", "rect"), meta.get("mid_window", "none"),
                int(meta.get("mid_at", -1)), pol)),
            meta.get("scale", "ones_over_n"))
        exp_mag = [abs(c) for c in expect]
        exp_phase = [cmath.phase(c) for c in expect]
        if not (out / "spectrum.csv").exists():
            print(f"  {case}: 缺 spectrum.csv")
            all_ok = False
            continue
        got_mag, got_phase = read_csv(out / "spectrum.csv")
        dref = ref.spectrum_error(got_mag, got_phase, exp_mag, exp_phase)
        gmag = load_col(FIX / "cases" / case / "golden_mag.txt")
        gphase = load_col(FIX / "cases" / case / "golden_phase.txt")
        dgold = ref.spectrum_error(got_mag, got_phase, gmag, gphase)
        gold_pass[case] = dgold <= cap
        fixed = meta.get("mid_window", "none") in ("none", "")
        ok = dref <= cap and (gold_pass[case] or not fixed)
        if fixed and not gold_pass[case]:
            ok = False  # 固定对照必须照常点亮
        all_ok = all_ok and ok
        print(f"  {case}: 重算{'吻合' if dref <= cap else '背离'}({dref:.3e}) "
              f"黄金{'过' if gold_pass[case] else '未过'}({dgold:.3e}) -> {'pass' if ok else 'fail'}")

    # 互斥：改窗点 q4 与 h2 的过/不过必须相反；镜像夹具与之互补。
    excl = gold_pass.get("midwin_q4") != gold_pass.get("midwin_h2")
    if excl:
        # 镜像核对：同一改窗点的两套黄金，必须一过一灭。
        for base, mirror in (("midwin_q4", "midwin_q4_keep"), ("midwin_h2", "midwin_h2_rewire")):
            run = run_case(mirror, pol, cap, binp, "jia")
            meta = meta_of(mirror)
            expect = ref.apply_scale(
                ref.fft_forward(ref.apply_window_switch(
                    load_signal(mirror), meta.get("window", "rect"),
                    meta.get("mid_window", "none"), int(meta.get("mid_at", -1)), pol)),
                meta.get("scale", "ones_over_n"))
            gmag = load_col(FIX / "cases" / mirror / "golden_mag.txt")
            gphase = load_col(FIX / "cases" / mirror / "golden_phase.txt")
            gm, gp = read_csv(run["out"] / "spectrum.csv")
            dg = ref.spectrum_error(gm, gp, gmag, gphase)
            mpass = dg <= cap
            if mpass == gold_pass[base]:
                print(f"  互斥核对失败：{base} 与镜像 {mirror} 同为{'过' if mpass else '未过'}")
                excl = False
    else:
        print("  互斥核对失败：q4 与 h2 过关状态未成对相反")
    if len(used_policies) > 1:
        print(f"  口径被临时改换：{sorted(used_policies)}")
        all_ok = False
    all_ok = all_ok and excl
    print(f"甲套结论：{'吻合' if all_ok else '未吻合'}（互斥={'成立' if excl else '不成立'}）")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
