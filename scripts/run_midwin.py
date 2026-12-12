#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""半程改窗同场合跑：四档场景 + 固定对照 + 翻转互斥 + 邻槽隔离 + 双探针 + 内存安检。

用法：
  python3 scripts/run_midwin.py            # 用 data/fixtures/midwin_policy.txt 锁定的口径
  SPECFOLD_MIDWIN_POLICY=rewire python3 scripts/run_midwin.py   # 临时翻转（不落盘）
退出码 0 表示全部成立。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    from harness import suite

    pol = suite.midwin_policy()
    print(f"半程改窗口径={pol}")
    v = suite.midwin_view()
    print("半程改窗：", v["summary"])
    for r in v.get("table", {}).get("rows", []):
        print("  ", r)
    for ln in v.get("lines", []):
        print("  -", ln)
    a = suite.asan_view()
    print("内存安检：", a["summary"])
    for r in a.get("table", {}).get("rows", []):
        print("  ", r)
    ok = bool(v.get("ok")) and bool(a.get("ok"))
    print("同场结论：", "全部成立" if ok else "仍有未成立项")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
