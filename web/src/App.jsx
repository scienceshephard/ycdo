import React, { useEffect, useMemo, useState } from "react";
import { api } from "./api.js";
import PatternDetail from "./components/PatternDetail.jsx";
import SparqlConsole from "./components/SparqlConsole.jsx";
import Evaluation from "./components/Evaluation.jsx";
import Ontology from "./components/Ontology.jsx";

function DrumMark() {
  return (
    <svg className="mark" width="40" height="46" viewBox="0 0 40 46" aria-hidden="true">
      <path d="M7 4 L33 4 L26 23 L33 42 L7 42 L14 23 Z" fill="#1a2342" />
      <path d="M7 4 L33 4 L31 8 L9 8 Z" fill="#b1432b" />
      <path d="M7 42 L33 42 L31 38 L9 38 Z" fill="#b1432b" />
      {[0, 1, 2, 3].map((i) => (
        <line key={i} x1={9 + i * 5.5} y1="8" x2={14 + i * 3} y2="23" stroke="#c5882a" strokeWidth="1" />
      ))}
      {[0, 1, 2, 3].map((i) => (
        <line key={"b" + i} x1={14 + i * 3} y1="23" x2={9 + i * 5.5} y2="38" stroke="#c5882a" strokeWidth="1" />
      ))}
    </svg>
  );
}

function FacetRail({ facetsMeta, facets, filters, onToggle, onClear }) {
  const active = Object.values(filters).some((a) => a && a.length);
  return (
    <aside className="facet-rail">
      {active && <button className="clearbtn" style={{ marginBottom: 16 }} onClick={onClear}>Clear all filters</button>}
      {facetsMeta.map((f) => {
        const items = (facets && facets[f.key]) || [];
        if (!items.length) return null;
        return (
          <div className="facet-group" key={f.key}>
            <h4>{f.label}</h4>
            {items.map((it) => {
              const sel = (filters[f.key] || []).includes(it.value);
              return (
                <div key={it.value} className={`facet-item ${sel ? "sel" : ""}`} onClick={() => onToggle(f.key, it.value)}>
                  <span className="v"><span className="box" />{it.value}</span>
                  <span className="c">{it.count}</span>
                </div>
              );
            })}
          </div>
        );
      })}
    </aside>
  );
}

function ResultCard({ r, onOpen }) {
  const inferred = r.orishaAll.filter((o) => !r.orishaAsserted.includes(o));
  return (
    <article className={`card fam-${r.family}`} onClick={() => onOpen(r.code)}>
      <h3 className="ttl">{r.title}</h3>
      <div className="code">{r.code} · {r.drummer}</div>
      <div className="chips">
        {r.orishaAsserted.map((o) => <span key={o} className="chip orisha">{o}</span>)}
        {inferred.map((o) => <span key={o} className="chip orisha inferred">{o} ⁺</span>)}
        {r.ceremony && <span className="chip">{r.ceremony}</span>}
        {r.ratio && <span className="chip">{r.ratio}</span>}
        {r.region && <span className="chip region">{r.region}</span>}
        {r.instrument && <span className="chip">{r.instrument}</span>}
        {r.lineage && <span className="chip">{r.lineage}</span>}
      </div>
    </article>
  );
}

const TABS = [["search", "Search"], ["sparql", "SPARQL"], ["eval", "Evaluation"], ["ontology", "Ontology"]];

export default function App() {
  const [tab, setTab] = useState("search");
  const [stats, setStats] = useState(null);
  const [facetsMeta, setFacetsMeta] = useState([]);
  const [text, setText] = useState("");
  // Facet selections can be supplied in the URL (?orisha=Obatala&expand=1) so a
  // particular view is shareable and reproducible, e.g. for figures in a paper.
  const [filters, setFilters] = useState(() => {
    const qs = new URLSearchParams(window.location.search);
    const f = {};
    for (const k of ["orisha", "ceremony", "ratio", "instrument", "family", "region", "lineage", "validation"]) {
      const v = qs.getAll(k).flatMap((x) => x.split(","));
      if (v.length) f[k] = v;
    }
    return f;
  });
  const [expand, setExpand] = useState(
    () => new URLSearchParams(window.location.search).get("expand") !== "0");
  const [data, setData] = useState(null);
  const [detail, setDetail] = useState(null);

  useEffect(() => { api.stats().then(setStats); api.facets().then((d) => setFacetsMeta(d.facets)); }, []);

  const query = useMemo(() => ({ text, filters, expand }), [text, filters, expand]);
  useEffect(() => {
    const id = setTimeout(() => api.search(query).then(setData), text ? 180 : 0);
    return () => clearTimeout(id);
  }, [query]);

  const toggle = (key, value) => setFilters((f) => {
    const cur = new Set(f[key] || []);
    cur.has(value) ? cur.delete(value) : cur.add(value);
    const next = { ...f, [key]: [...cur] };
    if (!next[key].length) delete next[key];
    return next;
  });
  const clear = () => { setFilters({}); setText(""); };

  return (
    <div className="app">
      <header className="masthead">
        <div className="brandrow">
          <div className="brand">
            <DrumMark />
            <div className="wordmark">YCDO Archive
              <span className="sub">A semantic metadata retrieval system for Yorùbá cultural drum archives</span>
            </div>
          </div>
          {stats && (
            <div className="stat-strip">
              <div className="stat"><b>{stats.patterns}</b><span>patterns</span></div>
              <div className="stat"><b>{stats.triples}</b><span>RDF triples</span></div>
              <div className="stat"><b>{stats.inferred}</b><span>inferred</span></div>
            </div>
          )}
        </div>
        <nav className="tabs">
          {TABS.map(([k, l]) => (
            <button key={k} className={tab === k ? "active" : ""} onClick={() => setTab(k)}>{l}</button>
          ))}
        </nav>
      </header>

      {tab === "search" && (
        <>
          <div className="searchbar">
            <input type="text" placeholder="Search titles and drummers, or filter by facet…" value={text} onChange={(e) => setText(e.target.value)} />
            <label className="expand-toggle" onClick={() => setExpand((x) => !x)}>
              <span className={`switch ${expand ? "on" : ""}`} /> Ontology expansion
            </label>
          </div>
          <div className="split">
            <FacetRail facetsMeta={facetsMeta} facets={data && data.facets} filters={filters} onToggle={toggle} onClear={clear} />
            <section>
              <div className="results-head">
                <span className="count">{data ? data.total : "…"} pattern{data && data.total === 1 ? "" : "s"}</span>
                <span className="note">{expand ? "semantic · expansion on" : "keyword · expansion off"}</span>
              </div>
              <div className="cards">
                {data && data.results.map((r) => <ResultCard key={r.code} r={r} onOpen={setDetail} />)}
                {data && data.results.length === 0 && <div className="loading">No patterns match these filters.</div>}
              </div>
            </section>
          </div>
        </>
      )}

      {tab === "sparql" && <SparqlConsole />}
      {tab === "eval" && <Evaluation />}
      {tab === "ontology" && <Ontology />}

      <footer className="foot">
        <span>YCDO · ontology-driven retrieval over the Yorùbá drum corpus</span>
        <span>RDF · SPARQL · OWL · Dublin Core · CIDOC CRM</span>
      </footer>

      {detail && <PatternDetail code={detail} onClose={() => setDetail(null)} />}
    </div>
  );
}
