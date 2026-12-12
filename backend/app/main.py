"""
谱折控制面：只回 title/summary/lines/table/report/ok，禁止把原始结构包甩给页面。
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from harness import suite

app = FastAPI(title="谱折", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def ui_only(payload: dict) -> dict:
    out: dict[str, Any] = {
        "title": payload.get("title") or "",
        "summary": payload.get("summary") or "",
        "lines": list(payload.get("lines") or []),
    }
    if payload.get("table") is not None:
        out["table"] = payload["table"]
    if payload.get("report"):
        out["report"] = payload["report"]
    if "ok" in payload:
        out["ok"] = bool(payload["ok"])
    return out


@app.get("/api/health")
def health():
    return ui_only(
        {
            "title": "健康",
            "summary": "谱折控制面可用",
            "lines": ["时域样条折演观测就绪"],
            "ok": True,
        }
    )


@app.get("/api/catalog")
def api_catalog():
    return ui_only(suite.catalog_view())


@app.post("/api/transform")
def api_transform():
    return ui_only(suite.run_transform())


@app.get("/api/spectrum")
def api_spectrum():
    return ui_only(suite.spectrum_view())


@app.get("/api/bitrev")
def api_bitrev():
    return ui_only(suite.bitrev_view())


@app.get("/api/window")
def api_window():
    return ui_only(suite.window_view())


@app.get("/api/midwin")
def api_midwin():
    return ui_only(suite.midwin_view())


@app.get("/api/phase")
def api_phase():
    return ui_only(suite.phase_view())


@app.get("/api/length")
def api_length():
    return ui_only(suite.length_view())


@app.post("/api/memory")
def api_memory():
    return ui_only(suite.asan_view())


@app.post("/api/dual")
def api_dual():
    return ui_only(suite.dual_view())


@app.post("/api/batch")
def api_batch():
    return ui_only(suite.batch_view())


@app.post("/api/suite")
def api_suite():
    return ui_only(suite.suite_view())


@app.get("/api/guide")
def api_guide():
    return ui_only(suite.guide_view())
