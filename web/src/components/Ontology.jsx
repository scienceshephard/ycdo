import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Ontology() {
  const [o, setO] = useState(null);
  useEffect(() => { api.ontology().then(setO); }, []);
  if (!o) return <div className="loading">Loading ontology…</div>;
  return (
    <div>
      <p className="lead">The Yorùbá Cultural Drum Ontology (YCDO). Classes model the entities of the archive; object properties connect them. Properties marked <em>inverse</em> or <em>sub-property</em> are exploited by the reasoner.</p>
      <div className="onto-grid">
        <div>
          <h4 className="section-h">Classes ({o.classes.length})</h4>
          <div className="taglist">
            {o.classes.map((c) => <span className="tag" key={c.iri}>{c.local}</span>)}
          </div>
        </div>
        <div>
          <h4 className="section-h">Object properties ({o.properties.length})</h4>
          <table className="proptable">
            <thead><tr><th>Property</th><th>Domain → Range</th><th>Axioms</th></tr></thead>
            <tbody>
              {o.properties.map((p) => (
                <tr key={p.iri}>
                  <td>{p.local}</td>
                  <td className="meta">{p.domain || "—"} → {p.range || "—"}</td>
                  <td className="meta">{[p.inverseOf && `inverseOf ${p.inverseOf}`, p.subPropertyOf && `subPropertyOf ${p.subPropertyOf}`].filter(Boolean).join("; ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
