// view.js — derive presentation structures from the triple store.
import { NS } from "./store.js";
const { ycdo, rdf, rdfs, dc, owl } = NS;
const local = (iri) => (iri || "").split(/[#/]/).pop();

const PRED_KIND = {
  hasOrishaAssociation: "orisha", performedInCeremony: "ceremony",
  hasRhythmicRatio: "ratio", leadInstrument: "instrument", usesInstrument: "instrument",
  performedBy: "drummer", hasRecording: "recording", family: "family",
  recordedInRegion: "region", belongsToLineage: "lineage", forOrisha: "orisha",
};

function labelOf(store, iri) {
  return store.one(iri, rdfs + "label") || store.one(iri, dc + "title") || local(iri);
}

// Build a small instance graph (1–2 hops) for one pattern, for visualisation.
export function instanceGraph(store, pid) {
  const nodes = new Map();
  const edges = [];
  const addNode = (iri, kind) => { if (!nodes.has(iri)) nodes.set(iri, { id: iri, label: labelOf(store, iri), kind, code: local(iri) }); };
  addNode(pid, "pattern");

  for (const t of store.match(pid, null, null)) {
    const pl = local(t.p);
    if (t.p === rdf + "type") {
      addNode(t.o, "class");
      edges.push({ from: pid, to: t.o, label: "rdf:type", inferred: false, dashed: true });
      continue;
    }
    if (t.oType !== "iri") continue;
    const kind = PRED_KIND[pl];
    if (!kind) continue;
    addNode(t.o, kind);
    edges.push({ from: pid, to: t.o, label: pl, inferred: !!t.inferred, dashed: false });

    // second hop for recording -> region and drummer -> lineage
    if (kind === "recording") {
      for (const r of store.match(t.o, ycdo + "recordedInRegion", null)) {
        addNode(r.o, "region");
        edges.push({ from: t.o, to: r.o, label: "recordedInRegion", inferred: false, dashed: false });
      }
    }
    if (kind === "drummer") {
      for (const r of store.match(t.o, ycdo + "belongsToLineage", null)) {
        addNode(r.o, "lineage");
        edges.push({ from: t.o, to: r.o, label: "belongsToLineage", inferred: false, dashed: false });
      }
    }
  }
  return { nodes: [...nodes.values()], edges };
}

export function patternDetail(store, pid) {
  const triples = store.match(pid, null, null).map((t) => ({
    p: local(t.p), o: t.oType === "iri" ? labelOf(store, t.o) : t.o, oType: t.oType, inferred: !!t.inferred,
  }));
  return { id: pid, code: local(pid), triples, graph: instanceGraph(store, pid) };
}

export function ontologySummary(store) {
  const classes = store.subjects(rdf + "type", owl + "Class").map((c) => ({ iri: c, label: labelOf(store, c), local: local(c) }));
  const props = store.subjects(rdf + "type", owl + "ObjectProperty").map((p) => ({
    iri: p, local: local(p),
    domain: local(store.one(p, rdfs + "domain")),
    range: local(store.one(p, rdfs + "range")),
    inverseOf: local(store.one(p, owl + "inverseOf")),
    subPropertyOf: local(store.one(p, rdfs + "subPropertyOf")),
  }));
  return { classes, properties: props };
}
