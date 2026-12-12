import React, { useCallback, useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";

async function api(path, opts) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.summary || data.detail || res.statusText);
  return data;
}

// 右侧竖索引：命名刻意避开热格/脉宽/路存/串帧菜单
const NAV = [
  ["/", "样条入库"],
  ["/fold", "折演取样"],
  ["/bins", "频箱对读"],
  ["/order", "位序翻检"],
  ["/weights", "窗权清册"],
  ["/midwin", "半程改窗"],
  ["/phase", "相位册页"],
  ["/length", "长度拒收"],
  ["/memory", "内存安检"],
  ["/dual", "双槽互证"],
  ["/batch", "成批抽检"],
  ["/final", "终卷合读"],
  ["/intro", "入门说明"],
];

function Panel({ title, data, err, busy, onRun, runLabel, onReload }) {
  const verdict =
    data?.ok === true ? "本项过关" : data?.ok === false ? "本项未过" : "";
  return (
    <article className="panel">
      <div className="panel-head">
        <h1>{data?.title || title}</h1>
        {verdict && (
          <span className={`badge ${data.ok ? "pass" : "fail"}`}>{verdict}</span>
        )}
      </div>
      {err && <p className="fault">{err}</p>}
      <p className="lead">{data?.summary || (busy ? "正在取数…" : "尚未取数")}</p>
      {!!data?.lines?.length && (
        <ol className="facts">
          {data.lines.map((line, i) => (
            <li key={i}>
              <span className="idx">{String(i + 1).padStart(2, "0")}</span>
              <span>{line}</span>
            </li>
          ))}
        </ol>
      )}
      {data?.report && <div className="memo">{data.report}</div>}
      {data?.table?.headers && (
        <table className="grid-table">
          <thead>
            <tr>
              {data.table.headers.map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(data.table.rows || []).map((row, i) => (
              <tr key={i}>
                {row.map((cell, j) => (
                  <td key={j}>{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="actions">
        {onRun && (
          <button type="button" disabled={busy} onClick={onRun}>
            {busy ? "执行中…" : runLabel || "执行"}
          </button>
        )}
        {onReload && (
          <button type="button" className="ghost" disabled={busy} onClick={onReload}>
            {busy ? "读取中…" : "重新读取"}
          </button>
        )}
      </div>
    </article>
  );
}

function usePage(path, method = "GET") {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      const d = await api(path, method === "POST" ? { method: "POST", body: "{}" } : undefined);
      setData(d);
    } catch (e) {
      setErr(String(e.message || e));
    } finally {
      setBusy(false);
    }
  }, [path, method]);
  useEffect(() => {
    if (method === "GET") load();
  }, [load, method]);
  return { data, err, busy, load };
}

function CatalogPage() {
  const { data, err, busy, load } = usePage("/api/catalog");
  return <Panel title="样条入库" data={data} err={err} busy={busy} onReload={load} />;
}
function FoldPage() {
  const { data, err, busy, load } = usePage("/api/transform", "POST");
  return (
    <Panel title="折演取样" data={data} err={err} busy={busy} onRun={load} runLabel="开始折演" />
  );
}
function BinsPage() {
  const { data, err, busy, load } = usePage("/api/spectrum");
  return <Panel title="频箱对读" data={data} err={err} busy={busy} onReload={load} />;
}
function OrderPage() {
  const { data, err, busy, load } = usePage("/api/bitrev");
  return <Panel title="位序翻检" data={data} err={err} busy={busy} onReload={load} />;
}
function WeightsPage() {
  const { data, err, busy, load } = usePage("/api/window");
  return <Panel title="窗权清册" data={data} err={err} busy={busy} onReload={load} />;
}
function MidwinPage() {
  const { data, err, busy, load } = usePage("/api/midwin", "POST");
  return (
    <Panel title="半程改窗" data={data} err={err} busy={busy} onRun={load} runLabel="复现四档" />
  );
}
function PhasePage() {
  const { data, err, busy, load } = usePage("/api/phase");
  return <Panel title="相位册页" data={data} err={err} busy={busy} onReload={load} />;
}
function LengthPage() {
  const { data, err, busy, load } = usePage("/api/length");
  return <Panel title="长度拒收" data={data} err={err} busy={busy} onReload={load} />;
}
function MemoryPage() {
  const { data, err, busy, load } = usePage("/api/memory", "POST");
  return (
    <Panel title="内存安检" data={data} err={err} busy={busy} onRun={load} runLabel="开检" />
  );
}
function DualPage() {
  const { data, err, busy, load } = usePage("/api/dual", "POST");
  return (
    <Panel title="双槽互证" data={data} err={err} busy={busy} onRun={load} runLabel="互证" />
  );
}
function BatchPage() {
  const { data, err, busy, load } = usePage("/api/batch", "POST");
  return (
    <Panel title="成批抽检" data={data} err={err} busy={busy} onRun={load} runLabel="抽检" />
  );
}
function FinalPage() {
  const { data, err, busy, load } = usePage("/api/suite", "POST");
  return (
    <Panel title="终卷合读" data={data} err={err} busy={busy} onRun={load} runLabel="合读裁定" />
  );
}
function IntroPage() {
  const { data, err, busy, load } = usePage("/api/guide");
  return <Panel title="入门说明" data={data} err={err} busy={busy} onReload={load} />;
}

export default function App() {
  return (
    <div className="shell">
      <div className="canvas">
        <header className="hero">
          <p className="hero-brand">谱折</p>
          <p className="hero-note">
            时域样条频域折演工作台：入库、折演、频箱对读与内存安检同页合取，不做播放器或报表皮。
          </p>
        </header>
        <Routes>
          <Route path="/" element={<CatalogPage />} />
          <Route path="/fold" element={<FoldPage />} />
          <Route path="/bins" element={<BinsPage />} />
          <Route path="/order" element={<OrderPage />} />
          <Route path="/weights" element={<WeightsPage />} />
          <Route path="/midwin" element={<MidwinPage />} />
          <Route path="/phase" element={<PhasePage />} />
          <Route path="/length" element={<LengthPage />} />
          <Route path="/memory" element={<MemoryPage />} />
          <Route path="/dual" element={<DualPage />} />
          <Route path="/batch" element={<BatchPage />} />
          <Route path="/final" element={<FinalPage />} />
          <Route path="/intro" element={<IntroPage />} />
        </Routes>
      </div>
      <aside className="rail" aria-label="页面索引">
        <div className="rail-brand">谱折</div>
        <div className="rail-meta">
          spectrum fold desk
          <br />
          观测口 8600
        </div>
        <nav>
          {NAV.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"}>
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
    </div>
  );
}
