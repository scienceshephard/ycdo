// sparql.js
// A minimal SPARQL SELECT evaluator supporting PREFIX declarations, SELECT with
// variables or *, a WHERE block of basic graph patterns using ; and , shortcuts,
// and an optional LIMIT. Enough to run the competency-question queries from the
// paper against the in-memory triple store.

import { NS } from "./store.js";

const DEFAULT_PREFIXES = {
  "rdf:": NS.rdf, "rdfs:": NS.rdfs, "owl:": NS.owl,
  "ycdo:": NS.ycdo, "id:": NS.id, "dc:": NS.dc,
};

function tokenize(q) {
  return q.match(/<[^>]*>|"(?:[^"\\]|\\.)*"|[?$][A-Za-z0-9_]+|[{}.;,]|[^\s{}.;,]+/g) || [];
}

export function runSparql(store, query) {
  const prefixes = { ...DEFAULT_PREFIXES };
  const tokens = tokenize(query);
  let i = 0;

  const isVar = (t) => t && (t[0] === "?" || t[0] === "$");
  function term(tok) {
    if (isVar(tok)) return { type: "var", value: tok.slice(1) };
    if (tok[0] === "<") return { type: "iri", value: tok.slice(1, -1) };
    if (tok[0] === '"') return { type: "literal", value: tok.slice(1, -1) };
    if (/^-?\d+(\.\d+)?$/.test(tok)) return { type: "literal", value: tok };
    if (tok === "a") return { type: "iri", value: NS.rdf + "type" };
    const idx = tok.indexOf(":");
    if (idx >= 0) {
      const pfx = tok.slice(0, idx + 1), local = tok.slice(idx + 1);
      if (prefixes[pfx] !== undefined) return { type: "iri", value: prefixes[pfx] + local };
    }
    return { type: "literal", value: tok };
  }

  // PREFIX lines
  while (i < tokens.length && /^prefix$/i.test(tokens[i])) {
    prefixes[tokens[i + 1]] = tokens[i + 2].slice(1, -1);
    i += 3;
  }
  if (!/^select$/i.test(tokens[i])) throw new Error("Only SELECT queries are supported");
  i += 1;

  const projection = [];
  let star = false;
  while (i < tokens.length && !/^where$/i.test(tokens[i]) && tokens[i] !== "{") {
    if (tokens[i] === "*") star = true;
    else if (isVar(tokens[i])) projection.push(tokens[i].slice(1));
    i += 1;
  }
  if (/^where$/i.test(tokens[i])) i += 1;
  if (tokens[i] === "{") i += 1;

  // parse BGP
  const patterns = [];
  let subj = null, pred = null;
  while (i < tokens.length && tokens[i] !== "}") {
    if (tokens[i] === ".") { subj = null; pred = null; i += 1; continue; }
    if (tokens[i] === ";") { i += 1; pred = term(tokens[i++]); const o = term(tokens[i++]); patterns.push([subj, pred, o]); continue; }
    if (tokens[i] === ",") { i += 1; const o = term(tokens[i++]); patterns.push([subj, pred, o]); continue; }
    if (subj === null) subj = term(tokens[i++]);
    pred = term(tokens[i++]);
    const o = term(tokens[i++]);
    patterns.push([subj, pred, o]);
  }
  if (tokens[i] === "}") i += 1;
  let limit = Infinity;
  if (i < tokens.length && /^limit$/i.test(tokens[i])) limit = parseInt(tokens[i + 1], 10);

  // evaluate
  let bindings = [{}];
  for (const [s, p, o] of patterns) {
    const next = [];
    for (const b of bindings) {
      const sV = s.type === "var" ? (b[s.value] ?? null) : s.value;
      const pV = p.type === "var" ? (b[p.value] ?? null) : p.value;
      const oV = o.type === "var" ? (b[o.value] ?? null) : o.value;
      for (const t of store.match(sV, pV, oV)) {
        const nb = { ...b };
        let ok = true;
        if (s.type === "var") { if (nb[s.value] !== undefined && nb[s.value] !== t.s) ok = false; else nb[s.value] = t.s; }
        if (ok && p.type === "var") { if (nb[p.value] !== undefined && nb[p.value] !== t.p) ok = false; else nb[p.value] = t.p; }
        if (ok && o.type === "var") { if (nb[o.value] !== undefined && nb[o.value] !== t.o) ok = false; else nb[o.value] = t.o; }
        if (ok) next.push(nb);
      }
    }
    bindings = next;
  }

  const vars = star ? [...new Set(bindings.flatMap((b) => Object.keys(b)))] : projection;
  const seen = new Set();
  const rows = [];
  for (const b of bindings) {
    const row = {};
    for (const v of vars) row[v] = shorten(b[v]);
    const key = JSON.stringify(row);
    if (!seen.has(key)) { seen.add(key); rows.push(row); }
    if (rows.length >= limit) break;
  }
  return { vars, rows };
}

export function shorten(value) {
  if (value === undefined || value === null) return "";
  for (const [pfx, base] of Object.entries(DEFAULT_PREFIXES)) {
    if (value.startsWith(base)) return pfx + value.slice(base.length);
  }
  return value;
}
