// fuseki.js — SPARQL client for the Apache Jena Fuseki endpoint.
// All semantic work (storage, reasoning, SPARQL) happens in Fuseki. This module
// only issues queries and reshapes results for the API layer. Two services are
// configured in fuseki/ycdo-config.ttl: /ycdo answers over the inference model
// (property chain, inverse, sub-property materialised by fuseki/ycdo.rules) and
// /ycdo-base answers over the plain asserted triples. Comparing the two is the
// keyword-versus-semantic condition from the paper.

const FUSEKI = process.env.FUSEKI_URL || "http://localhost:3030";
const ENDPOINT = { inferred: `${FUSEKI}/ycdo/sparql`, asserted: `${FUSEKI}/ycdo-base/sparql` };

export const NS = {
  ycdo: "https://ycdo.org/ontology/",
  id: "https://ycdo.org/id/",
  dc: "http://purl.org/dc/terms/",
  rdf: "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
  rdfs: "http://www.w3.org/2000/01/rdf-schema#",
  owl: "http://www.w3.org/2002/07/owl#",
};

export const PREFIXES = Object.entries(NS)
  .map(([p, iri]) => `PREFIX ${p}: <${iri}>`)
  .join("\n");

const local = (iri) => (iri || "").split(/[#/]/).pop();

export async function sparql(query, { inferred = true } = {}) {
  const res = await fetch(inferred ? ENDPOINT.inferred : ENDPOINT.asserted, {
    method: "POST",
    headers: {
      "Content-Type": "application/sparql-query",
      Accept: "application/sparql-results+json",
    },
    body: query,
  });
  if (!res.ok) throw new Error((await res.text()).trim() || `Fuseki returned ${res.status}`);
  return res.json();
}

// SELECT returning [{var: {type, value}}] binding rows.
async function select(query, opts) {
  return (await sparql(PREFIXES + "\n" + query, opts)).results.bindings;
}

async function ask(query, opts) {
  return (await sparql(PREFIXES + "\n" + query, opts)).boolean;
}

export function shorten(value) {
  if (value === undefined || value === null) return "";
  for (const [pfx, base] of Object.entries(NS)) {
    if (value.startsWith(base)) return pfx + ":" + value.slice(base.length);
  }
  return value;
}

// ---------------------------------------------------------------------------
// Pattern index: one record per DrumPattern with display values for every
// facet dimension. Orisha comes twice — asserted only (base endpoint) and
// asserted plus inferred (reasoning endpoint) — which is what the UI's
// ontology-expansion toggle and the evaluation harness switch between.
// ---------------------------------------------------------------------------

export async function buildIndex() {
  const rows = await select(`
    SELECT ?p ?code ?title ?family ?familyL ?tempo ?ratioL ?ratio ?instL ?inst
           ?cerL ?cer ?regL ?reg ?linL ?lin ?drummer ?validation ?recUri WHERE {
      ?p a ycdo:DrumPattern ; dc:identifier ?code ; dc:title ?title .
      OPTIONAL { ?p ycdo:family ?family . OPTIONAL { ?family rdfs:label ?familyL } }
      OPTIONAL { ?p ycdo:tempoBpm ?tempo }
      OPTIONAL { ?p ycdo:hasRhythmicRatio ?ratio . OPTIONAL { ?ratio rdfs:label ?ratioL } }
      OPTIONAL { ?p ycdo:leadInstrument ?inst . OPTIONAL { ?inst rdfs:label ?instL } }
      OPTIONAL { ?p ycdo:performedInCeremony ?cer . OPTIONAL { ?cer rdfs:label ?cerL } }
      OPTIONAL { ?p ycdo:hasRecording ?rec .
        OPTIONAL { ?rec ycdo:recordingUri ?recUri }
        OPTIONAL { ?rec ycdo:recordedInRegion ?reg . OPTIONAL { ?reg rdfs:label ?regL } } }
      OPTIONAL { ?p ycdo:performedBy ?d .
        OPTIONAL { ?d rdfs:label ?drummer }
        OPTIONAL { ?d ycdo:belongsToLineage ?lin . OPTIONAL { ?lin rdfs:label ?linL } } }
      OPTIONAL { ?p ycdo:validationStatus ?validation }
    } ORDER BY ?code`);

  const orishaQuery = `
    SELECT ?p ?o ?oL WHERE {
      ?p a ycdo:DrumPattern ; ycdo:hasOrishaAssociation ?o .
      OPTIONAL { ?o rdfs:label ?oL }
    } ORDER BY ?o`;
  const [assertedRows, allRows] = await Promise.all([
    select(orishaQuery, { inferred: false }),
    select(orishaQuery, { inferred: true }),
  ]);
  const group = (rs) => {
    const m = new Map();
    for (const r of rs) {
      const k = r.p.value;
      if (!m.has(k)) m.set(k, []);
      const label = r.oL ? r.oL.value : local(r.o.value);
      if (!m.get(k).includes(label)) m.get(k).push(label);
    }
    return m;
  };
  const orishaAsserted = group(assertedRows);
  const orishaAll = group(allRows);

  const v = (b) => (b ? b.value : null);
  const labelled = (labelB, iriB) => (labelB ? labelB.value : iriB ? local(iriB.value) : null);

  const records = new Map();
  for (const r of rows) {
    const pid = r.p.value;
    if (records.has(pid)) continue; // guard against OPTIONAL row fan-out
    records.set(pid, {
      id: pid,
      code: v(r.code),
      title: v(r.title) || "",
      family: labelled(r.familyL, r.family),
      tempo: v(r.tempo),
      ratio: r.ratio ? labelled(r.ratioL, r.ratio) : null,
      instrument: labelled(r.instL, r.inst),
      ceremony: labelled(r.cerL, r.cer),
      region: labelled(r.regL, r.reg),
      lineage: labelled(r.linL, r.lin),
      drummer: v(r.drummer),
      validation: v(r.validation),
      recordingUri: v(r.recUri),
      orishaAsserted: orishaAsserted.get(pid) || [],
      orishaAll: orishaAll.get(pid) || [],
    });
  }
  return [...records.values()];
}

// ---------------------------------------------------------------------------
// Pattern detail: the pattern's triples with inferred flags (a triple present
// on the reasoning endpoint but absent from the base endpoint is inferred),
// plus a small instance graph for visualisation.
// ---------------------------------------------------------------------------

const PRED_KIND = {
  hasOrishaAssociation: "orisha", performedInCeremony: "ceremony",
  hasRhythmicRatio: "ratio", leadInstrument: "instrument", usesInstrument: "instrument",
  performedBy: "drummer", hasRecording: "recording", family: "family",
  recordedInRegion: "region", belongsToLineage: "lineage", forOrisha: "orisha",
};

export async function patternDetail(code) {
  const pid = NS.id + code;
  if (!(await ask(`ASK { <${pid}> a ycdo:DrumPattern }`))) return null;

  const tripleQuery = `
    SELECT ?pred ?o ?oL ?oT WHERE {
      <${pid}> ?pred ?o .
      OPTIONAL { ?o rdfs:label ?oL }
      OPTIONAL { ?o dc:title ?oT }
    } ORDER BY ?pred ?o`;
  const [inf, base] = await Promise.all([
    select(tripleQuery, { inferred: true }),
    select(tripleQuery, { inferred: false }),
  ]);
  const assertedSet = new Set(base.map((r) => r.pred.value + " " + r.o.value));

  const labelOf = (r) => (r.oL ? r.oL.value : r.oT ? r.oT.value : local(r.o.value));
  const triples = inf.map((r) => ({
    p: local(r.pred.value),
    o: r.o.type === "uri" ? labelOf(r) : r.o.value,
    oType: r.o.type === "uri" ? "iri" : "literal",
    inferred: !assertedSet.has(r.pred.value + " " + r.o.value),
  }));

  // instance graph: the focal pattern, its typed links, and a second hop for
  // recording -> region and drummer -> lineage.
  const nodes = new Map();
  const edges = [];
  const addNode = (iri, label, kind) => {
    if (!nodes.has(iri)) nodes.set(iri, { id: iri, label, kind, code: local(iri) });
  };
  const title = inf.find((r) => r.pred.value === NS.dc + "title" && r.o.type !== "uri");
  addNode(pid, title ? title.o.value : code, "pattern");
  for (const r of inf) {
    const predLocal = local(r.pred.value);
    if (r.pred.value === NS.rdf + "type") {
      addNode(r.o.value, labelOf(r), "class");
      edges.push({ from: pid, to: r.o.value, label: "rdf:type", inferred: false, dashed: true });
      continue;
    }
    if (r.o.type !== "uri") continue;
    const kind = PRED_KIND[predLocal];
    if (!kind) continue;
    addNode(r.o.value, labelOf(r), kind);
    edges.push({
      from: pid, to: r.o.value, label: predLocal,
      inferred: !assertedSet.has(r.pred.value + " " + r.o.value), dashed: false,
    });
  }
  const hops = await select(`
    SELECT ?from ?pred ?to ?toL WHERE {
      { <${pid}> ycdo:hasRecording ?from . ?from ycdo:recordedInRegion ?to .
        BIND(ycdo:recordedInRegion AS ?pred) }
      UNION
      { <${pid}> ycdo:performedBy ?from . ?from ycdo:belongsToLineage ?to .
        BIND(ycdo:belongsToLineage AS ?pred) }
      OPTIONAL { ?to rdfs:label ?toL }
    }`);
  for (const r of hops) {
    if (!nodes.has(r.from.value)) continue;
    const kind = PRED_KIND[local(r.pred.value)];
    addNode(r.to.value, r.toL ? r.toL.value : local(r.to.value), kind);
    edges.push({ from: r.from.value, to: r.to.value, label: local(r.pred.value), inferred: false, dashed: false });
  }

  return { id: pid, code, triples, graph: { nodes: [...nodes.values()], edges } };
}

// ---------------------------------------------------------------------------
// Ontology summary and dataset statistics.
// ---------------------------------------------------------------------------

export async function ontologySummary() {
  const dedupe = (rows, key) => {
    const m = new Map();
    for (const r of rows) if (!m.has(r[key].value)) m.set(r[key].value, r);
    return [...m.values()];
  };
  const [classRows, propRows] = await Promise.all([
    select(`SELECT ?c ?cL WHERE { ?c a owl:Class . FILTER(isIRI(?c))
            OPTIONAL { ?c rdfs:label ?cL } } ORDER BY ?c`, { inferred: false }),
    select(`SELECT ?prop ?dom ?rng ?inv ?sub WHERE { ?prop a owl:ObjectProperty .
            OPTIONAL { ?prop rdfs:domain ?dom }
            OPTIONAL { ?prop rdfs:range ?rng }
            OPTIONAL { ?prop owl:inverseOf ?inv }
            OPTIONAL { ?prop rdfs:subPropertyOf ?sub } } ORDER BY ?prop`, { inferred: false }),
  ]);
  return {
    classes: dedupe(classRows, "c").map((r) => ({
      iri: r.c.value, label: r.cL ? r.cL.value : local(r.c.value), local: local(r.c.value),
    })),
    properties: dedupe(propRows, "prop").map((r) => ({
      iri: r.prop.value,
      local: local(r.prop.value),
      domain: local(r.dom && r.dom.value),
      range: local(r.rng && r.rng.value),
      inverseOf: local(r.inv && r.inv.value),
      subPropertyOf: local(r.sub && r.sub.value),
    })),
  };
}

export async function stats(patternCount) {
  const count = async (inferred) => {
    const rows = await select(`SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }`, { inferred });
    return parseInt(rows[0].n.value, 10);
  };
  const [total, asserted] = await Promise.all([count(true), count(false)]);
  return { patterns: patternCount, triples: total, asserted, inferred: total - asserted };
}
