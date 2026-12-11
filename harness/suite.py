# -*- coding: utf-8 -*-
"""谱折观测合取：编译折演、黄金对照、内存安检；只产出可展示字段。"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(os.environ.get("SPECFOLD_ROOT", "/app"))
FIX = ROOT / "data" / "fixtures"
RUNS = ROOT / "data" / "runs"
BUILD = ROOT / "build"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _err_cap() -> float:
    return float((_read(FIX / "err_cap.txt").strip() or "0.000001"))


def _default_case() -> str:
    return (_read(FIX / "default_case.txt").strip() or "tone16_k3")


def _ensure_built() -> dict[str, Any]:
    normal = BUILD / "normal" / "fft_solve"
    asan = BUILD / "asan" / "fft_solve"
    if normal.exists() and asan.exists():
        return {"ok": True, "summary": "折演算子已就绪", "lines": [str(normal), str(asan)]}
    proc = subprocess.run(
        ["bash", str(ROOT / "scripts" / "build_solver.sh")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=600,
    )
    lines = [ln for ln in (proc.stdout + "\n" + proc.stderr).splitlines() if ln.strip()][-12:]
    ok = proc.returncode == 0 and normal.exists() and asan.exists()
    return {"ok": ok, "summary": "编译完成" if ok else "编译未通过", "lines": lines or ["无编译输出"]}


def _parse(text: str) -> dict[str, Any]:
    ok = None
    max_err = None
    cap = None
    summary = ""
    lines: list[str] = []
    for ln in text.splitlines():
        if ln.startswith("OK="):
            ok = ln.split("=", 1)[1].strip() == "1"
        elif ln.startswith("MAX_ABS_ERR="):
            try:
                max_err = float(ln.split("=", 1)[1].strip())
            except ValueError:
                pass
        elif ln.startswith("ERR_CAP="):
            try:
                cap = float(ln.split("=", 1)[1].strip())
            except ValueError:
                pass
        elif ln.startswith("SUMMARY="):
            summary = ln.split("=", 1)[1].strip()
        elif ln.startswith("LINE="):
            lines.append(ln.split("=", 1)[1].strip())
    return {"ok": ok, "max_abs_err": max_err, "err_cap": cap, "summary": summary, "lines": lines}


def _run_case(case: str, bin_path: Path | None = None) -> dict[str, Any]:
    RUNS.mkdir(parents=True, exist_ok=True)
    build = _ensure_built()
    if not build["ok"]:
        return {"title": "折演取样", "summary": "折演算子未就绪", "lines": build["lines"], "ok": False}
    bin_path = bin_path or (BUILD / "normal" / "fft_solve")
    case_dir = FIX / "cases" / case
    out_dir = RUNS / case
    cap = _err_cap()
    proc = subprocess.run(
        [str(bin_path), str(case_dir), str(out_dir), str(cap)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    parsed = _parse(proc.stdout)
    lines = list(parsed["lines"])
    if proc.stderr.strip():
        lines.extend([ln for ln in proc.stderr.splitlines() if ln.strip()][-4:])
    ok = parsed["ok"] if parsed["ok"] is not None else proc.returncode == 0
    return {
        "title": "折演取样",
        "summary": parsed["summary"] or ("折演完成" if ok else "折演未过"),
        "lines": lines or [f"样条={case}", f"返回码={proc.returncode}"],
        "ok": bool(ok),
        "max_abs_err": parsed["max_abs_err"],
        "err_cap": parsed["err_cap"] if parsed["err_cap"] is not None else cap,
        "case": case,
    }


def catalog_view() -> dict[str, Any]:
    names = [ln.strip() for ln in _read(FIX / "catalog.txt").splitlines() if ln.strip()]
    rows = []
    for name in names:
        label = _read(FIX / "cases" / name / "label.txt").strip() or name
        meta = _read(FIX / "cases" / name / "meta.txt")
        n = "?"
        for ln in meta.splitlines():
            if ln.startswith("n "):
                n = ln.split()[1]
        rows.append([name, label, n])
    return {
        "title": "样条入库",
        "summary": f"已登记 {len(rows)} 条时域样条，默认用 {_default_case()}",
        "lines": [f"默认样条={_default_case()}", f"误差帽={_err_cap()}"],
        "table": {"headers": ["编号", "说明", "长度"], "rows": rows},
        "ok": len(rows) > 0,
    }


def run_transform() -> dict[str, Any]:
    r = _run_case(_default_case())
    r["title"] = "折演取样"
    return r


def spectrum_view() -> dict[str, Any]:
    case = _default_case()
    r = _run_case(case)
    out_csv = RUNS / case / "spectrum.csv"
    rows = []
    if out_csv.exists():
        for i, ln in enumerate(out_csv.read_text(encoding="utf-8").splitlines()[1:]):
            parts = ln.split(",")
            if len(parts) >= 3:
                rows.append([parts[0], parts[1], parts[2]])
            if i >= 15:
                rows.append(["…", "其余箱略", ""])
                break
    return {
        "title": "频箱对读",
        "summary": r.get("summary") or "尚未折演",
        "lines": [
            f"样条={case}",
            f"最大偏差={r.get('max_abs_err')}",
            f"误差帽={r.get('err_cap')}",
        ] + list(r.get("lines") or [])[:6],
        "table": {"headers": ["箱号", "幅值", "相位"], "rows": rows},
        "ok": bool(r.get("ok")),
    }


def bitrev_view() -> dict[str, Any]:
    # observational: confirm permute order for n=8 by reading signal length + stating expected
    case = "tone8_k1"
    sig = _read(FIX / "cases" / case / "signal.txt").strip().splitlines()
    n = len(sig)
    bits = n.bit_length() - 1
    mapping = []
    for i in range(n):
        j = int(f"{i:0{bits}b}"[::-1], 2) if bits else 0
        mapping.append([str(i), str(j)])
    r = _run_case(case)
    return {
        "title": "位序翻检",
        "summary": "八拍样条的位序重排对照；折演须与黄金频箱同过",
        "lines": [f"样条={case}", f"长度={n}", f"折演结论={r.get('summary')}"],
        "table": {"headers": ["原位", "重排后"], "rows": mapping},
        "ok": bool(r.get("ok")),
    }


def window_view() -> dict[str, Any]:
    rows = []
    for name in ("tone16_k3", "hann16_k2", "hamming16_k2"):
        meta = _read(FIX / "cases" / name / "meta.txt")
        win = "?"
        for ln in meta.splitlines():
            if ln.startswith("window "):
                win = ln.split()[1]
        label = _read(FIX / "cases" / name / "label.txt").strip()
        rows.append([name, label, win])
    return {
        "title": "窗权清册",
        "summary": "登记各样条采用的窗权口径（矩形 / 汉窗 / 海明）",
        "lines": ["窗权改变后黄金频箱必须同步，否则对读必红"],
        "table": {"headers": ["编号", "说明", "窗权"], "rows": rows},
        "ok": True,
    }


def phase_view() -> dict[str, Any]:
    r = _run_case("phase_dense32")
    return {
        "title": "相位册页",
        "summary": r.get("summary") or "相位密样尚未折演",
        "lines": [f"样条=phase_dense32"] + list(r.get("lines") or []),
        "ok": bool(r.get("ok")),
        "report": "相位偏差按主值折叠后与幅值偏差一并进误差帽。",
    }


def length_view() -> dict[str, Any]:
    return {
        "title": "长度拒收",
        "summary": "当前基线对非二的幂长度执行拒收；补齐策略留作分叉埋面",
        "lines": [
            "拒收开启时：非二的幂直接整笔失败",
            "拒收关闭且未实现补齐时：折演会在蝶形阶段失败",
            f"基线样条 pad_reject_meta 长度合法，误差帽={_err_cap()}",
        ],
        "ok": True,
    }


def asan_view() -> dict[str, Any]:
    build = _ensure_built()
    if not build["ok"]:
        return {"title": "内存安检", "summary": "无法开检", "lines": build["lines"], "ok": False}
    r = _run_case(_default_case(), BUILD / "asan" / "fft_solve")
    r["title"] = "内存安检"
    if r.get("ok"):
        r["summary"] = "内存安检通过，且频箱仍落帽内"
    else:
        r["summary"] = "内存安检未过或频箱超帽"
    return r


def dual_view() -> dict[str, Any]:
    a = _run_case("dual_slot16")
    b = _run_case("dual_slot16_b")
    ok = bool(a.get("ok")) and bool(b.get("ok"))
    return {
        "title": "双槽互证",
        "summary": "甲槽听左册、乙槽听右册，两套频箱须各自落帽且互不串册",
        "lines": [
            f"听甲：{a.get('summary')}",
            f"听乙：{b.get('summary')}",
            f"甲偏差={a.get('max_abs_err')}",
            f"乙偏差={b.get('max_abs_err')}",
        ],
        "ok": ok,
    }


def batch_view() -> dict[str, Any]:
    names = [ln.strip() for ln in _read(FIX / "batch_list.txt").splitlines() if ln.strip()]
    parts = []
    rows = []
    for name in names:
        r = _run_case(name)
        parts.append(r)
        rows.append([name, "过" if r.get("ok") else "未过", str(r.get("max_abs_err"))])
    bad = sum(1 for p in parts if not p.get("ok"))
    mode = _read(FIX / "batch_mode.txt").strip() or "all_must_pass"
    if mode == "all_must_pass":
        ok = bad == 0
        summary = "成批全部过关" if ok else "成批存在未过条目"
    else:
        ok = bad < len(parts)
        summary = "成批切除坏条后仍有存活" if ok else "成批全灭"
    return {
        "title": "成批抽检",
        "summary": summary,
        "lines": [f"口径={mode}", f"条目={len(parts)}", f"未过={bad}"],
        "table": {"headers": ["编号", "结果", "最大偏差"], "rows": rows},
        "ok": ok,
    }


def suite_view() -> dict[str, Any]:
    checks = [
        ("样条入库", catalog_view()),
        ("折演取样", run_transform()),
        ("频箱对读", spectrum_view()),
        ("内存安检", asan_view()),
        ("双槽互证", dual_view()),
        ("成批抽检", batch_view()),
    ]
    rows = [[name, "过" if v.get("ok") else "未过", v.get("summary") or ""] for name, v in checks]
    ok = all(v.get("ok") for _, v in checks)
    return {
        "title": "终卷合读",
        "summary": "全部合取页通过" if ok else "仍有合取页未过",
        "lines": [f"合取项={len(checks)}", f"通过项={sum(1 for _, v in checks if v.get('ok'))}"],
        "table": {"headers": ["合取页", "结果", "摘要"], "rows": rows},
        "ok": ok,
    }


def guide_view() -> dict[str, Any]:
    return {
        "title": "入门说明",
        "summary": "谱折用于时域样条的频域折演观测：入库、折演、对读、安检、双槽与成批须同时成立。",
        "lines": [
            "左侧主画布看表与结论，右侧竖条切换页面",
            "页面只展示标题、摘要、条目与表格，不展示原始结构包",
            "改动折演算子后请重新编译并重跑终卷合读",
        ],
        "ok": True,
        "report": "本观测面不提供音乐播放、报表导出或命令行玩具入口。",
    }
