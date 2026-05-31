import React, { useEffect, useState } from "react";
import { api } from "../api.js";

const pct = (x) => `${Math.round(x * 100)}%`;
const ROWS = [
  ["precision", "Precision"],
  ["recall", "Recall"],
  ["f1", "F1 score"],
  ["map", "MAP"],
  ["coverage", "CQ coverage"],
];

function MetricCard({ title, macro, semantic }) {
  return (
    <div className={`mcard ${semantic ? "semantic" : ""}`}>
      <h3>{title}</h3>
      <div className="bars">
        {ROWS.map(([k, lab]) => (
          <div className="bar-row" key={k}>
            <span className="lab">{lab}</span>
            <span className="track"><span className="fill" style={{ width: pct(macro[k]) }} /></span>
            <span className="val">{pct(macro[k])}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Evaluation() {
  const [data, setData] = useState(null);
  useEffect(() => { api.evaluation().then(setData); }, []);
  if (!data) return <div className="loading">Running evaluation harness…</div>;
  const cqs = data.configured.perQuestion;
  return (
    <div>
      <p className="lead">Retrieval is scored against a curator gold standard. <em>Semantic</em> retrieval uses ontology query expansion; <em>keyword</em> retrieval does not. The contrast is the point: expansion recovers patterns linked only through their ceremony.</p>
      <div className="metric-cards">
        <MetricCard title="Semantic retrieval (with expansion)" macro={data.semantic.macro} semantic />
        <MetricCard title="Keyword retrieval (no expansion)" macro={data.keyword.macro} />
      </div>
      <h4 className="section-h">Per competency question (as configured)</h4>
      <table className="cq-table">
        <thead>
          <tr><th>ID</th><th className="q">Question</th><th>Precision</th><th>Recall</th><th>F1</th><th>Ret / Rel</th></tr>
        </thead>
        <tbody>
          {cqs.map((q) => (
            <tr key={q.id}>
              <td><code>{q.id}</code></td>
              <td className="q">{q.question}</td>
              <td>{pct(q.precision)}</td>
              <td><span className={`pill ${q.recall >= 0.999 ? "good" : "warn"}`}>{pct(q.recall)}</span></td>
              <td>{q.f1.toFixed(2)}</td>
              <td><code>{q.retrieved} / {q.relevant}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
