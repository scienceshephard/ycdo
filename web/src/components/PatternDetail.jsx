import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import GraphView from "./GraphView.jsx";

export default function PatternDetail({ code, onClose }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.pattern(code).then(setD); }, [code]);

  const field = (p) => d.triples.find((t) => t.p === p);
  const val = (p) => { const f = field(p); return f ? f.o : "—"; };

  return (
    <div className="overlay" onClick={onClose}>
      <div className="sheet" onClick={(e) => e.stopPropagation()}>
        {!d ? <div className="loading">Loading pattern…</div> : (
          <>
            <div className="sheet-head">
              <div>
                <h2>{val("title")}</h2>
                <div className="code">{d.code} · {val("family")}</div>
              </div>
              <button className="x" onClick={onClose}>×</button>
            </div>
            <div className="sheet-body">
              <div className="detail-grid">
                <div>
                  <h4 className="section-h">Cultural metadata</h4>
                  <dl className="kv">
                    <dt>Orisha</dt><dd>{d.triples.filter(t => t.p === "hasOrishaAssociation").map(t => t.o + (t.inferred ? " (inferred)" : "")).join(", ") || "—"}</dd>
                    <dt>Ceremony</dt><dd>{val("performedInCeremony")}</dd>
                    <dt>Ratio</dt><dd>{val("hasRhythmicRatio")}</dd>
                    <dt>Lead</dt><dd>{val("leadInstrument")}</dd>
                    <dt>Drummer</dt><dd>{val("performedBy")}</dd>
                    <dt>Tempo</dt><dd>{val("tempoBpm")} bpm</dd>
                    <dt>Status</dt><dd>{val("validationStatus")}</dd>
                  </dl>
                  <div className="player">
                    <button className="play" title="Play (placeholder)">▶</button>
                    <div className="wave">{Array.from({ length: 40 }).map((_, i) => (
                      <i key={i} style={{ height: `${6 + Math.abs(Math.sin(i * 1.3)) * 18}px` }} />
                    ))}</div>
                  </div>
                  <div className="uri" style={{ marginTop: 6 }}>recording: {val("recordingUri")}</div>
                </div>
                <div>
                  <h4 className="section-h">Instance graph</h4>
                  <GraphView graph={d.graph} />
                </div>
              </div>

              <div className="triples">
                <h4>RDF triples · subject {d.code}</h4>
                <table className="tr">
                  <tbody>
                    {d.triples.map((t, i) => (
                      <tr key={i}>
                        <td className="p">ycdo:{t.p}</td>
                        <td>{t.o}{t.inferred && <span className="inf">inferred</span>}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
