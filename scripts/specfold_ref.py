# -*- coding: utf-8 -*-
"""谱折参考实现：窗权、半程改窗、基数 2 折演与频箱。供夹具生成与两套复现脚本共用。"""
from __future__ import annotations

import cmath
import math

# 半程改窗口径（对外只有两种，且互为对面）。
MIDWIN_POLICIES = ("rewire", "keep")


def normalize_policy(policy: str) -> str:
    p = (policy or "").strip().lower()
    if p in ("rewire", "whole", "reapply"):
        return "rewire"
    if p in ("keep", "front", "preserve"):
        return "keep"
    return p


def is_valid_policy(policy: str) -> bool:
    return normalize_policy(policy) in MIDWIN_POLICIES


def window_coeff(mode: str, i: int, n: int) -> float:
    if mode in ("rect", "none", "", None):
        return 1.0
    if mode == "hann":
        return 0.5 * (1.0 - math.cos(2.0 * math.pi * i / (n - 1)))
    if mode == "hamming":
        return 0.54 - 0.46 * math.cos(2.0 * math.pi * i / (n - 1))
    raise ValueError(f"unknown window: {mode}")


def window_weights(old_mode: str, new_mode: str, at: int, policy: str, n: int) -> list[float]:
    """返回逐样点的窗权乘积。

    new_mode 缺省（none/空）时整段施加 old_mode，常规样条不受影响。
    policy=rewire：整条缓冲按 new_mode 从头整段重乘（抹去前半段旧乘积）。
    policy=keep  ：前 at 个样点保留 old_mode 乘积，其后新装入样点乘 new_mode。
    """
    if new_mode in ("none", "", None):
        return [window_coeff(old_mode, i, n) for i in range(n)]
    at = max(0, min(int(at), n))
    pol = normalize_policy(policy)
    out = []
    for i in range(n):
        if pol == "rewire":
            out.append(window_coeff(new_mode, i, n))
        elif pol == "keep":
            out.append(window_coeff(old_mode, i, n) if i < at else window_coeff(new_mode, i, n))
        else:
            raise ValueError(f"unknown midwin policy: {policy}")
    return out


def apply_window_switch(x: list[complex], old_mode: str, new_mode: str, at: int,
                        policy: str) -> list[complex]:
    n = len(x)
    w = window_weights(old_mode, new_mode, at, policy, n)
    return [c * ww for c, ww in zip(x, w)]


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


def apply_scale(x: list[complex], mode: str) -> list[complex]:
    n = len(x)
    s = {"ones_over_n": 1.0 / n, "ones_over_sqrt_n": 1.0 / math.sqrt(n), "unity": 1.0}[mode]
    return [c * s for c in x]


def spectrum(work: list[complex]) -> tuple[list[float], list[float]]:
    return [abs(c) for c in work], [cmath.phase(c) for c in work]


def fold(signal: list[complex], meta: dict, policy: str) -> list[complex]:
    """按 meta 与所选半程改窗口径折演，返回已归一化的频箱。"""
    work = apply_window_switch(
        signal,
        meta.get("window", "rect"),
        meta.get("mid_window", "none"),
        int(meta.get("mid_at", -1)),
        policy,
    )
    return apply_scale(fft_forward(work), meta.get("scale", "ones_over_n"))


def spectrum_error(got_mag: list[float], got_phase: list[float],
                   ref_mag: list[float], ref_phase: list[float],
                   quiet: float = 1e-9) -> float:
    m = 0.0
    for gm, gp, rm, rp in zip(got_mag, got_phase, ref_mag, ref_phase):
        e = abs(gm - rm)
        if gm >= quiet or rm >= quiet:
            dp = gp - rp
            while dp > math.pi:
                dp -= 2.0 * math.pi
            while dp < -math.pi:
                dp += 2.0 * math.pi
            e = max(e, abs(dp))
        m = max(m, e)
    return m


def sidelobe_error(got_mag: list[float], got_phase: list[float],
                   ref_mag: list[float], ref_phase: list[float],
                   quiet: float = 1e-9) -> float:
    """排除主峰（参考幅值最大箱）后的最大偏差，用来对读旁瓣形态。"""
    if not ref_mag:
        return 0.0
    peak = max(range(len(ref_mag)), key=lambda i: ref_mag[i])
    m = 0.0
    for i, (gm, gp, rm, rp) in enumerate(zip(got_mag, got_phase, ref_mag, ref_phase)):
        if i == peak:
            continue
        e = abs(gm - rm)
        if gm >= quiet or rm >= quiet:
            dp = gp - rp
            while dp > math.pi:
                dp -= 2.0 * math.pi
            while dp < -math.pi:
                dp += 2.0 * math.pi
            e = max(e, abs(dp))
        m = max(m, e)
    return m
