# -*- coding: utf-8 -*-
"""谱折观测合取：编译折演、黄金对照、内存安检；只产出可展示字段。"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import specfold_ref as _ref  # noqa: E402

ROOT = Path(os.environ.get("SPECFOLD_ROOT", "/app"))
if not ROOT.exists() and Path("/workspace").exists():
    ROOT = Path("/workspace")
FIX = ROOT / "data" / "fixtures"
RUNS = ROOT / "data" / "runs"
BUILD = ROOT / "build"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _err_cap() -> float:
    return float((_read(FIX / "err_cap.txt").strip() or "0.000001"))


def _default_case() -> str:
    return (_read(FIX / "default_case.txt").strip() or "tone16_k3")


def midwin_policy() -> str:
    """当前生效的半程改窗口径；读盘后归一，非法或缺省时锁回 keep。"""
    raw = os.environ.get("SPECFOLD_MIDWIN_POLICY") or _read(FIX / "midwin_policy.txt").strip()
    pol = (_ref.normalize_policy(raw) if raw else "") or "keep"
    return pol if _ref.is_valid_policy(pol) else "keep"


def _midwin_list() -> list[str]:
    return [ln.split("#", 1)[0].strip()
            for ln in _read(FIX / "midwin_list.txt").splitlines()
            if ln.split("#", 1)[0].strip()]


def _midwin_dual() -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in _read(FIX / "midwin_dual.txt").splitlines():
        ln = ln.split("#", 1)[0].strip()
        if "=" in ln:
            k, v = ln.split("=", 1)
            out[k.strip()] = v.strip()
    return out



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


def _run_case(case: str, bin_path: Path | None = None,
              policy: str | None = None) -> dict[str, Any]:
    RUNS.mkdir(parents=True, exist_ok=True)
    build = _ensure_built()
    if not build["ok"]:
        return {"title": "折演取样", "summary": "折演算子未就绪", "lines": build["lines"], "ok": False}
    bin_path = bin_path or (BUILD / "normal" / "fft_solve")
    case_dir = FIX / "cases" / case
    out_dir = RUNS / case
    cap = _err_cap()
    env = dict(os.environ)
    env["SPECFOLD_MIDWIN_POLICY"] = policy or midwin_policy()
    proc = subprocess.run(
        [str(bin_path), str(case_dir), str(out_dir), str(cap)],
        cwd=str(ROOT),
        env=env,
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
        "policy": env["SPECFOLD_MIDWIN_POLICY"],
    }


def _meta_fields(case: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in _read(FIX / "cases" / case / "meta.txt").splitlines():
        parts = ln.split()
        if len(parts) >= 2:
            out[parts[0]] = parts[1]
    return out


def _segment_text(case: str) -> str:
    m = _meta_fields(case)
    n = int(m.get("n", "0") or 0)
    nw = m.get("mid_window", "none")
    if nw in ("none", "", None):
        return "固定窗权，无分段"
    at = max(0, min(int(m.get("mid_at", "-1") or -1), n))
    return f"前段={at} 后段={n - at}（{m.get('window', '?')}→{nw} @ {at}）"


def catalog_view() -> dict[str, Any]:
    names = [ln.strip() for ln in _read(FIX / "catalog.txt").splitlines() if ln.strip()]
    rows = []
    midwin_rows = []
    for name in names:
        label = _read(FIX / "cases" / name / "label.txt").strip() or name
        m = _meta_fields(name)
        n = m.get("n", "?")
        rows.append([name, label, n])
        if m.get("mid_window", "none") not in ("none", ""):
            midwin_rows.append([name, label, _segment_text(name)])
    return {
        "title": "样条入库",
        "summary": f"已登记 {len(rows)} 条时域样条，默认用 {_default_case()}",
        "lines": [
            f"默认样条={_default_case()}",
            f"误差帽={_err_cap()}",
            f"半程改窗口径={midwin_policy()}",
        ],
        "table": {"headers": ["编号", "说明", "长度"], "rows": rows},
        "report": "半程改窗样条的分段长度：\n"
        + ("\n".join(f"{r[0]}：{r[2]}" for r in midwin_rows) if midwin_rows else "（无）"),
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


def _registered_window_name(name: str) -> str:
    m = _meta_fields(name)
    win = m.get("window", "?")
    nw = m.get("mid_window", "none")
    if nw not in ("none", ""):
        # 口径决定清册登记窗名：整段重乘登记新窗权，前半保留登记混合窗权。
        if midwin_policy() == "rewire":
            return nw
        return f"{win}+{nw}(混合)"
    return win


def window_view() -> dict[str, Any]:
    rows = []
    for name in ("tone16_k3", "hann16_k2", "hamming16_k2"):
        label = _read(FIX / "cases" / name / "label.txt").strip()
        rows.append([name, label, _registered_window_name(name)])
    for name in _midwin_list():
        label = _read(FIX / "cases" / name / "label.txt").strip()
        rows.append([name, label, _registered_window_name(name)])

    pol = midwin_policy()
    # 左右两栏拆成两条并发探针，分别核验，绝不合并成一份读数。
    dual = _midwin_dual()
    left = dual.get("left", "")
    right = dual.get("right", "")
    left_r = _run_case(left) if left else {"ok": False, "summary": "未登记", "max_abs_err": None}
    right_r = _run_case(right) if right else {"ok": False, "summary": "未登记", "max_abs_err": None}
    probe_rows = [
        ["左栏", left, _registered_window_name(left) if left else "-", "过" if left_r.get("ok") else "未过"],
        ["右栏", right, _registered_window_name(right) if right else "-", "过" if right_r.get("ok") else "未过"],
    ]
    ok = bool(left_r.get("ok")) and bool(right_r.get("ok"))
    return {
        "title": "窗权清册",
        "summary": f"登记各样条窗权口径；当前半程改窗口径={pol}",
        "lines": [
            "窗权改变后黄金频箱必须同步，否则对读必红",
            f"半程改窗口径={pol}（整段重乘 / 前半保留，二者互斥）",
            f"左栏={left}：{left_r.get('summary')}",
            f"右栏={right}：{right_r.get('summary')}",
        ],
        "table": {"headers": ["编号", "说明", "窗权"], "rows": rows},
        "report": "左右两栏并发探针（分别核验，不合并）：\n"
        + "\n".join(f"{r[0]} {r[1]} 登记窗名={r[2]} 结论={r[3]}" for r in probe_rows),
        "ok": ok,
    }


def phase_view() -> dict[str, Any]:
    r = _run_case("phase_dense32")
    pol = midwin_policy()
    return {
        "title": "相位册页",
        "summary": r.get("summary") or "相位密样尚未折演",
        "lines": [
            f"样条=phase_dense32",
            f"半程改窗口径={pol}",
            "半程改窗样条的相位与旁瓣一并按所选口径进误差帽，不得伪装成矩形窗",
        ] + list(r.get("lines") or []),
        "ok": bool(r.get("ok")),
        "report": "相位偏差按主值折叠后与幅值偏差一并进误差帽；"
        "半程改窗时相位册页随口径翻转，若口径选错则相位与旁瓣结论错位。",
    }


def midwin_view() -> dict[str, Any]:
    """半程改窗四档场景 + 固定对照 + 翻转互斥 + 邻槽隔离 + 双探针。"""
    pol = midwin_policy()
    names = _midwin_list()
    rows = []
    ok_all = True
    for name in names:
        r = _run_case(name)
        m = _meta_fields(name)
        fixed = m.get("mid_window", "none") in ("none", "")
        tag = "固定对照" if fixed else f"改窗@{m.get('mid_at', '?')}"
        good = bool(r.get("ok"))
        if fixed:
            # 固定窗权对照须照常点亮；改窗档的过/不过由口径决定，由互斥项裁定。
            ok_all = ok_all and good
        rows.append([name, tag, str(r.get("max_abs_err")), "过" if good else "未过"])

    # 翻转互斥：四分之一处与二分之一处各有一份镜像夹具，任一时刻只允许一套口径通过。
    q4_base = _run_case("midwin_q4").get("ok")
    q4_mirror = _run_case("midwin_q4_keep").get("ok")
    h2_base = _run_case("midwin_h2").get("ok")
    h2_mirror = _run_case("midwin_h2_rewire").get("ok")
    xor_ok = (bool(q4_base) != bool(q4_mirror)) and (bool(h2_base) != bool(h2_mirror))
    if pol == "keep":
        xor_ok = xor_ok and bool(q4_mirror) and bool(h2_base)
    else:
        xor_ok = xor_ok and bool(q4_base) and bool(h2_mirror)

    # 邻槽隔离：左右两栏分别核验，且不因本路改窗口径漂移。
    dual = _midwin_dual()
    left = dual.get("left", "")
    right = dual.get("right", "")
    other_pol = "rewire" if pol == "keep" else "keep"
    left_r = _run_case(left) if left else {"ok": False}
    right_r = _run_case(right) if right else {"ok": False}
    left_o = _run_case(left, policy=other_pol) if left else {"ok": False}
    right_o = _run_case(right, policy=other_pol) if right else {"ok": False}
    iso_ok = (bool(left_r.get("ok")) == bool(left_o.get("ok")) and bool(left_r.get("ok"))
              and bool(right_r.get("ok")) == bool(right_o.get("ok")) and bool(right_r.get("ok")))

    # 双探针：甲套窗权复现、乙套旁瓣复现，分别核验，绝不合并成一份。
    def run_probe(script: str) -> tuple[bool, str]:
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / script)],
                              cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        return proc.returncode == 0, (proc.stdout.strip().splitlines() or [""])[-1]

    jia_ok, jia_tail = run_probe("probe_jia.py")
    yi_ok, yi_tail = run_probe("probe_yi.py")
    ok_all = ok_all and xor_ok and iso_ok and jia_ok and yi_ok
    return {
        "title": "半程改窗",
        "summary": f"半程改窗口径={pol}；四档场景与固定对照同跑，翻转互斥、邻槽隔离与双探针须同时成立",
        "lines": [
            f"半程改窗口径={pol}",
            f"四分之一处通过={q4_base}，镜像={q4_mirror}",
            f"二分之一处通过={h2_base}，镜像={h2_mirror}",
            f"翻转互斥={'成立' if xor_ok else '不成立'}（q4 与 h2 过关状态成对相反且随口径互换）",
            f"邻槽隔离={'成立' if iso_ok else '不成立'}（左 {left} / 右 {right} 不随本路改窗漂移）",
            f"甲套窗权复现：{jia_tail}",
            f"乙套旁瓣复现：{yi_tail}",
        ],
        "table": {"headers": ["编号", "场景", "最大偏差", "结果"], "rows": rows},
        "ok": ok_all,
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


def _run_asan(case: str, cap: float) -> dict[str, Any]:
    """跑一次 ASAN 折演。DEADLYSIGNAL 且无 ERROR 报告属加载期偶发（高熵 ASLR），重跑；
    真正的内存错误会带 ERROR: AddressSanitizer 报告，重跑不会掩盖。"""
    env = dict(os.environ)
    env["SPECFOLD_MIDWIN_POLICY"] = midwin_policy()
    env.setdefault("ASAN_OPTIONS", "detect_leaks=0")
    binp = BUILD / "asan" / "fft_solve"
    case_dir = FIX / "cases" / case
    out_dir = RUNS / ("asan_" + case)
    RUNS.mkdir(parents=True, exist_ok=True)
    last = {"ok": False, "text": "", "rc": None}
    for _ in range(4):
        try:
            proc = subprocess.run([str(binp), str(case_dir), str(out_dir), str(cap)],
                                  cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=25)
        except subprocess.TimeoutExpired:
            # 加载期死循环（高熵 ASLR 下 DEADLYSIGNAL 自旋），视为偶发，重跑。
            last = {"ok": False, "text": "DEADLYSIGNAL", "rc": None}
            continue
        text = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        last = {"ok": proc.returncode == 0, "text": text, "rc": proc.returncode}
        real_error = "ERROR: AddressSanitizer" in text
        loader_flake = "DEADLYSIGNAL" in text and not real_error
        if last["ok"] or (not real_error and not loader_flake):
            break
    return last


def asan_view() -> dict[str, Any]:
    build = _ensure_built()
    if not build["ok"]:
        return {"title": "内存安检", "summary": "无法开检", "lines": build["lines"], "ok": False}
    cap = _err_cap()
    cases = [_default_case()] + _midwin_list()
    rows = []
    clean = True
    for case in cases:
        r = _run_asan(case, cap)
        # 内存干净只看是否有 ASAN 报告；频箱是否落帽由口径决定，另行列出。
        bad = ("ERROR: AddressSanitizer" in r["text"]) or ("DEADLYSIGNAL" in r["text"])
        mem_ok = not bad and r["rc"] is not None
        clean = clean and mem_ok
        in_cap = bool(r["ok"])
        rows.append([case, "干净" if mem_ok else "有报告", "落帽" if in_cap else "超帽"])
    return {
        "title": "内存安检",
        "summary": ("内存安检干净通过；四档半程改窗场景与默认样条均无内存报告"
                    if clean else "内存安检出现报告"),
        "lines": [f"半程改窗口径={midwin_policy()}",
                  f"受检样条={len(cases)}（默认样条 + 四档半程改窗）",
                  "频箱落帽与否随口径与黄金锚定，互斥由半程改窗页裁定"],
        "table": {"headers": ["样条", "内存", "频箱"], "rows": rows},
        "ok": clean,
    }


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
        ("窗权清册", window_view()),
        ("相位册页", phase_view()),
        ("半程改窗", midwin_view()),
        ("内存安检", asan_view()),
        ("双槽互证", dual_view()),
        ("成批抽检", batch_view()),
    ]
    rows = [[name, "过" if v.get("ok") else "未过", v.get("summary") or ""] for name, v in checks]
    ok = all(v.get("ok") for _, v in checks)
    return {
        "title": "终卷合读",
        "summary": f"半程改窗口径={midwin_policy()}；"
        + ("全部合取页通过" if ok else "仍有合取页未过"),
        "lines": [
            f"半程改窗口径={midwin_policy()}",
            f"合取项={len(checks)}",
            f"通过项={sum(1 for _, v in checks if v.get('ok'))}",
        ],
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
