import { useCallback, useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, GeoJSON } from "react-leaflet";
import "./App.css";

const apiBase = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";
const adminToken = import.meta.env.VITE_ADMIN_TOKEN || "dev-admin-token";

async function apiGet(path) {
  const r = await fetch(`${apiBase}${path}`, {
    headers: { "X-Admin-Token": adminToken },
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || data.detail || r.statusText);
  return data;
}

async function apiPost(path, body) {
  const r = await fetch(`${apiBase}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Admin-Token": adminToken,
    },
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || data.detail || r.statusText);
  return data;
}

function statusClass(status) {
  if (!status) return "status-normal";
  const s = String(status).toLowerCase();
  if (s.includes("critical")) return "status-critical";
  if (s.includes("moderate")) return "status-moderate";
  return "status-normal";
}

export default function App() {
  const [regions, setRegions] = useState([]);
  const [slug, setSlug] = useState("");
  const [forestPayload, setForestPayload] = useState(null);
  const [p1s, setP1s] = useState("2024-01-01");
  const [p1e, setP1e] = useState("2024-01-03");
  const [analysis, setAnalysis] = useState(null);
  const [loadingRegions, setLoadingRegions] = useState(false);
  const [loadingForests, setLoadingForests] = useState(false);
  const [loadingAnalyze, setLoadingAnalyze] = useState(false);
  const [loadingVerify, setLoadingVerify] = useState(false);
  const [err, setErr] = useState("");
  const [verifyMsg, setVerifyMsg] = useState("");

  const loadRegions = useCallback(async () => {
    setLoadingRegions(true);
    setErr("");
    try {
      const data = await apiGet("/regions");
      const list = data.regions || [];
      setRegions(list);
      setSlug((prev) => prev || list[0]?.slug || "");
    } catch (e) {
      setErr(e.message || String(e));
    } finally {
      setLoadingRegions(false);
    }
  }, []);

  useEffect(() => {
    loadRegions();
  }, [loadRegions]);

  useEffect(() => {
    if (!slug) return;
    let cancelled = false;
    (async () => {
      setLoadingForests(true);
      setErr("");
      try {
        const data = await apiGet(`/forests/${encodeURIComponent(slug)}`);
        if (!cancelled) setForestPayload(data);
      } catch (e) {
        if (!cancelled) setErr(e.message || String(e));
      } finally {
        if (!cancelled) setLoadingForests(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [slug]);

  const center = useMemo(() => {
    if (forestPayload?.center_lat != null && forestPayload?.center_lon != null) {
      return [forestPayload.center_lat, forestPayload.center_lon];
    }
    return [17.385, 78.4867];
  }, [forestPayload]);

  async function runAnalyze() {
    setLoadingAnalyze(true);
    setErr("");
    setVerifyMsg("");
    setAnalysis(null);
    try {
      const q = new URLSearchParams({
        period1_start: p1s,
        period1_end: p1e,
      });
      const data = await apiGet(`/analyze/${encodeURIComponent(slug)}?${q.toString()}`);
      setAnalysis(data);
    } catch (e) {
      setErr(e.message || String(e));
    } finally {
      setLoadingAnalyze(false);
    }
  }

  async function runVerify(decision) {
    if (!analysis?.analysis_id) {
      setErr("Run analysis first.");
      return;
    }
    setLoadingVerify(true);
    setVerifyMsg("");
    try {
      const res = await apiPost("/verify", {
        analysis_id: analysis.analysis_id,
        decision,
      });
      if (res.alerts_sent) {
        setVerifyMsg(
          `Marked ILLEGAL — alerts dispatched (see server logs for SMS/email/fax simulation). Summary: ${JSON.stringify(res.alerts_summary)}`
        );
      } else {
        setVerifyMsg("Marked LEGAL — no alerts sent.");
      }
    } catch (e) {
      setErr(e.message || String(e));
    } finally {
      setLoadingVerify(false);
    }
  }

  const gj = analysis?.affected_geojson;

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1 className="brand">GaiaGuard Telangana</h1>
        <p className="sub">Admin · Telangana forest monitoring (satellite)</p>

        <div>
          <label htmlFor="region">Region</label>
          {loadingRegions && <div className="loading">Loading regions…</div>}
          <select
            id="region"
            value={slug}
            onChange={(e) => setSlug(e.target.value)}
            disabled={!regions.length}
          >
            {regions.map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label>Forests in region</label>
          {loadingForests && <div className="loading">Loading forests…</div>}
          {!loadingForests && forestPayload?.forests && (
            <ul className="forest-list">
              {forestPayload.forests.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          )}
        </div>

        <div>
          <label>
            Analysis window (max 3 days inclusive). A matching comparison window is chosen automatically
            after this range.
          </label>
          <div className="dates-grid">
            <div>
              <label>Start</label>
              <input type="date" value={p1s} onChange={(e) => setP1s(e.target.value)} />
            </div>
            <div>
              <label>End</label>
              <input type="date" value={p1e} onChange={(e) => setP1e(e.target.value)} />
            </div>
          </div>
        </div>

        <button
          type="button"
          className="btn-primary"
          onClick={runAnalyze}
          disabled={loadingAnalyze || !slug}
        >
          {loadingAnalyze ? "Analyzing…" : "Run analysis"}
        </button>

        {err && <p className="error">{err}</p>}

        <div className="panel" style={{ marginTop: "0.25rem" }}>
          <div style={{ fontSize: "0.8rem", opacity: 0.85 }}>Admin verification</div>
          <p style={{ fontSize: "0.78rem", opacity: 0.75, margin: "0.35rem 0" }}>
            Alerts are sent only if you mark <strong>Illegal</strong> (SMS/email simulated by default).
          </p>
          <div className="btn-row">
            <button
              type="button"
              className="btn-legal"
              disabled={!analysis?.analysis_id || loadingVerify}
              onClick={() => runVerify("legal")}
            >
              {loadingVerify ? "…" : "Legal"}
            </button>
            <button
              type="button"
              className="btn-illegal"
              disabled={!analysis?.analysis_id || loadingVerify}
              onClick={() => runVerify("illegal")}
            >
              {loadingVerify ? "…" : "Illegal"}
            </button>
          </div>
          {verifyMsg && (
            <p style={{ fontSize: "0.8rem", marginTop: "0.5rem", lineHeight: 1.35 }}>{verifyMsg}</p>
          )}
        </div>
      </aside>

      <main className="main">
        <div className="panel">
          <strong>Results</strong>
          {analysis && (
            <div style={{ marginTop: "0.5rem", lineHeight: 1.5, fontSize: "0.9rem" }}>
              <div>
                Status:{" "}
                <span className={`status-pill ${statusClass(analysis.status)}`}>
                  {analysis.status}
                </span>
              </div>
              <div>Forest loss %: {analysis.loss_percent}</div>
              {analysis.period1 && analysis.period2 && (
                <div style={{ fontSize: "0.82rem", opacity: 0.9 }}>
                  Windows: {analysis.period1.start} → {analysis.period1.end} (baseline), then{" "}
                  {analysis.period2.start} → {analysis.period2.end} (auto comparison)
                </div>
              )}
              <div>
                NDVI change (forest mean): {analysis.ndvi_change_forest} (threshold{" "}
                {analysis.ndvi_loss_threshold_used})
              </div>
              <div>Simulated / fallback GEE: {String(analysis.simulated)}</div>
              {analysis.error && (
                <div style={{ opacity: 0.85, marginTop: "0.35rem" }}>
                  Note: {analysis.error}
                </div>
              )}
            </div>
          )}
          {!analysis && <p style={{ opacity: 0.75 }}>Run analysis to see NDVI loss and status.</p>}
        </div>

        <div className="row-2">
          <div className="panel map-wrap">
            <MapContainer
              center={center}
              zoom={8}
              style={{ height: "100%", width: "100%" }}
              scrollWheelZoom
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {gj && gj.features?.length > 0 && (
                <GeoJSON
                  data={gj}
                  style={() => ({
                    color: "#ff7043",
                    weight: 2,
                    fillOpacity: 0.25,
                  })}
                />
              )}
            </MapContainer>
          </div>
          <div className="panel image-wrap">
            {analysis ? (
              <div className="compare-grid">
                <div className="compare-card">
                  <div className="compare-title">
                    Before ({analysis.period1?.start} to {analysis.period1?.end})
                  </div>
                  {analysis.period_images?.before_url ? (
                    <img
                      className="compare-image"
                      src={analysis.period_images.before_url}
                      alt={`Before period ${analysis.period1?.start} to ${analysis.period1?.end}`}
                    />
                  ) : (
                    <div className="image-fallback">Before-period image unavailable</div>
                  )}
                </div>
                <div className="compare-card">
                  <div className="compare-title">
                    After ({analysis.period2?.start} to {analysis.period2?.end})
                  </div>
                  {analysis.period_images?.after_url ? (
                    <img
                      className="compare-image"
                      src={analysis.period_images.after_url}
                      alt={`After period ${analysis.period2?.start} to ${analysis.period2?.end}`}
                    />
                  ) : (
                    <div className="image-fallback">After-period image unavailable</div>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ opacity: 0.7, padding: "1rem" }}>
                Before/after images appear after analysis.
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
