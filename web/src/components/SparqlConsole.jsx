import React, { useState } from "react";
import { api } from "../api.js";

const SAMPLES = [
  {
    name: "Sango patterns",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?code ?title WHERE {
  ?p a ycdo:DrumPattern ;
     dct:identifier ?code ;
     dct:title ?title ;
     ycdo:hasOrishaAssociation ycdo:Sango .
}`,
  },
  {
    name: "Obatala (chain-inferred)",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
PREFIX dct:  <http://purl.org/dc/terms/>
# FE4441-01/-02/-03 appear only because the property chain
# derives Obatala from the Festival of Orishanla.
SELECT ?code ?title WHERE {
  ?p a ycdo:DrumPattern ;
     dct:identifier ?code ;
     dct:title ?title ;
     ycdo:hasOrishaAssociation ycdo:Obatala .
}`,
  },
  {
    name: "Ternary rhythms in Pobe",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?code ?title WHERE {
  ?p a ycdo:DrumPattern ;
     dct:identifier ?code ;
     dct:title ?title ;
     ycdo:hasRhythmicRatio ycdo:Ratio-Ternary ;
     ycdo:hasRecording ?rec .
  ?rec ycdo:recordedInRegion ycdo:Pobe .
}`,
  },
  {
    name: "Egungun masquerade",
    q: `PREFIX ycdo: <https://ycdo.org/ontology/>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?code ?title WHERE {
  ?p a ycdo:DrumPattern ;
     dct:identifier ?code ;
     dct:title ?title ;
     ycdo:performedInCeremony ycdo:Egungun-Masquerade .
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
