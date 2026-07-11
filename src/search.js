// search.js
// Builds a per-pattern facet index from the triple store and answers faceted
// queries. The Orisha facet has two sources: asserted only, or asserted plus
// inferred (ceremony -> Orisha). The `expand` flag chooses between them, which
// is exactly the ontology-based query expansion described in the paper.

import { NS } from "./store.js";
import { shorten } from "./sparql.js";

const { ycdo, dc, rdf, rdfs } = NS;
const local = (iri) => (iri || "").split(/[#/]/).pop();

export const FACETS = [
  { key: "orisha", label: "Orisha" },
  { key: "ceremony", label: "Ceremony" },
  { key: "ratio", label: "Rhythmic ratio" },
  { key: "instrument", label: "Lead instrument" },
  { key: "family", label: "Drum family" },
  { key: "region", label: "Region" },
  { key: "lineage", label: "Lineage" },
  { key: "validation", label: "Validation" },
];

export function buildIndex(store) {
  const patterns = store.subjects(rdf + "type", ycdo + "DrumPattern");
  const records = [];
  for (const pid of patterns) {
    const rec = store.one(pid, ycdo + "hasRecording");
    const drummer = store.one(pid, ycdo + "performedBy");
    const region = rec ? store.one(rec, ycdo + "recordedInRegion") : null;
    const lineage = drummer ? store.one(drummer, ycdo + "belongsToLineage") : null;
    records.push({
      id: pid,
      code: store.one(pid, dc + "identifier"),
      title: store.one(pid, dc + "title") || "",
      family: local(store.one(pid, ycdo + "family")),
      tempo: store.one(pid, ycdo + "tempoBpm"),
      ratio: store.one(pid, ycdo + "hasRhythmicRatio") ? labelFor(store, store.one(pid, ycdo + "hasRhythmicRatio")) : null,
      instrument: labelFor(store, store.one(pid, ycdo + "leadInstrument")),
      ceremony: labelFor(store, store.one(pid, ycdo + "performedInCeremony")),
      region: labelFor(store, region),
      lineage: labelFor(store, lineage),
      drummer: drummer ? store.one(drummer, rdfs + "label") : null,
      validation: store.one(pid, ycdo + "validationStatus"),
      recordingUri: rec ? store.one(rec, ycdo + "recordingUri") : null,
      orishaAsserted: store.objects(pid, ycdo + "hasOrishaAssociation", { includeInferred: false }).map((o) => labelFor(store, o)),
      orishaAll: unique(store.objects(pid, ycdo + "hasOrishaAssociation", { includeInferred: true }).map((o) => labelFor(store, o))),
    });
  }
  return records;
}

function labelFor(store, iri) {
  if (!iri) return null;
  const lab = store.one(iri, rdfs + "label");
  return lab || local(iri);
}
function unique(a) { return [...new Set(a)]; }

function valuesFor(rec, key, expand) {
  switch (key) {
    case "orisha": return expand ? rec.orishaAll : rec.orishaAsserted;
    case "ceremony": return rec.ceremony ? [rec.ceremony] : [];
    case "ratio": return rec.ratio ? [rec.ratio] : [];
    case "instrument": return rec.instrument ? [rec.instrument] : [];
    case "family": return rec.family ? [rec.family] : [];
    case "region": return rec.region ? [rec.region] : [];
    case "lineage": return rec.lineage ? [rec.lineage] : [];
    case "validation": return rec.validation ? [rec.validation] : [];
    default: return [];
  }
}

function matchesDim(rec, key, selected, expand) {
  if (!selected || selected.length === 0) return true;
  const vals = valuesFor(rec, key, expand);
  return selected.some((s) => vals.includes(s));
}

// query: { text, filters:{dim:[values]}, expand:boolean }
export function search(index, query = {}) {
  const filters = query.filters || {};
  const expand = query.expand !== false; // default on
  const text = (query.text || "").trim().toLowerCase();

  const passesAll = (rec) =>
    FACETS.every((f) => matchesDim(rec, f.key, filters[f.key], expand)) &&
    (text === "" || rec.title.toLowerCase().includes(text) || (rec.drummer || "").toLowerCase().includes(text));

  const results = index.filter(passesAll);

  // faceted counts: for each dimension, count over the set filtered by every
  // OTHER active dimension (standard faceted-navigation behaviour).
  const facets = {};
  for (const f of FACETS) {
    const subset = index.filter((rec) =>
      FACETS.every((g) => (g.key === f.key ? true : matchesDim(rec, g.key, filters[g.key], expand))) &&
      (text === "" || rec.title.toLowerCase().includes(text) || (rec.drummer || "").toLowerCase().includes(text))
    );
    const counts = {};
    for (const rec of subset) for (const v of valuesFor(rec, f.key, expand)) counts[v] = (counts[v] || 0) + 1;
    facets[f.key] = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .map(([value, count]) => ({ value, count, selected: (filters[f.key] || []).includes(value) }));
  }

  return { total: results.length, results, facets, expand };
}
