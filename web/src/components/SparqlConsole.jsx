import React, { useState } from "react";
import { api } from "../api.js";

const SAMPLES = [
  {
    name: "Sango patterns",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
SELECT ?pattern ?title WHERE {
  ?pattern a ycdo:DrumPattern ;
           dc:title ?title ;
           ycdo:hasOrishaAssociation ycdo:Sango .
}`,
  },
  {
    name: "3:4 in Oyo State",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
SELECT ?pattern ?title WHERE {
  ?pattern a ycdo:DrumPattern ;
           dc:title ?title ;
           ycdo:hasRhythmicRatio ycdo:Ratio-3-4 ;
           ycdo:hasRecording ?rec .
  ?rec ycdo:recordedInRegion ycdo:Oyo .
}`,
  },
  {
    name: "Ayan Agalu lineage",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
SELECT ?pattern ?drummer WHERE {
  ?pattern ycdo:performedBy ?drummer .
  ?drummer ycdo:belongsToLineage ycdo:Ayan-Agalu .
}`,
  },
];

export default function SparqlConsole() {
  const [q, setQ] = useState(SAMPLES[0].q);
  const [out, setOut] = useState(null);
  const [err, setErr] = useState(null);
  const run = async () => {
    setErr(null);
    const r = await api.sparql(q);
    if (r.error) { setErr(r.error); setOut(null); } else setOut(r);
  };
  return (
    <div>
      <p className="lead">A live SPARQL endpoint over the knowledge graph. Queries run against the asserted <em>and</em> reasoner-inferred triples, so an Orisha query also returns patterns linked only through their ceremony.</p>
      <div className="samples" style={{ marginBottom: 12 }}>
        {SAMPLES.map((s) => <button key={s.name} onClick={() => setQ(s.q)}>{s.name}</button>)}
      </div>
      <textarea className="editor" value={q} onChange={(e) => setQ(e.target.value)} spellCheck={false} />
      <div className="runbar">
        <button className="btn primary" onClick={run}>Run query</button>
        {out && <span style={{ fontFamily: "var(--mono)", fontSize: 12, color: "var(--ink-3)" }}>{out.rows.length} row{out.rows.length === 1 ? "" : "s"}</span>}
      </div>
      {err && <div className="err" style={{ marginTop: 14 }}>{err}</div>}
      {out && out.rows.length > 0 && (
        <table className="res" style={{ marginTop: 16 }}>
          <thead><tr>{out.vars.map((v) => <th key={v}>?{v}</th>)}</tr></thead>
          <tbody>
            {out.rows.map((row, i) => (
              <tr key={i}>{out.vars.map((v) => <td key={v}>{row[v]}</td>)}</tr>
            ))}
          </tbody>
        </table>
      )}
      {out && out.rows.length === 0 && <div className="loading">No results.</div>}
    </div>
  );
}
