// graph.js
// Builds the knowledge graph: parses ycdo.ttl into the store, then converts the
// corpus JSON into RDF triples that reference the ontology vocabulary.

import { TripleStore, NS } from "./store.js";
import { parseTurtle } from "./turtle.js";

const { ycdo, id, dc, rdf, rdfs } = NS;

function slug(s) {
  return String(s).trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

// region label -> ontology individual (a couple need disambiguating suffixes)
const REGION_IRI = {
  Oyo: ycdo + "Oyo", Ondo: ycdo + "Ondo", Osun: ycdo + "Osun-Region",
  Ogun: ycdo + "Ogun-Region", Lagos: ycdo + "Lagos", Ekiti: ycdo + "Ekiti",
};
const RATIO_IRI = (r) => ycdo + "Ratio-" + r.replace(":", "-");

export function buildKnowledgeGraph(ttlText, corpus) {
  const store = new TripleStore();

  // 1. Ontology (TBox + vocabulary ABox)
  const { triples } = parseTurtle(ttlText);
  for (const t of triples) store.add(t.s, t.p, t.o, t.oType, false);

  // 2. Corpus -> triples
  for (const p of corpus.patterns) {
    const pid = id + p.pattern_id;
    const a = p.cultural_annotation;
    store.add(pid, rdf + "type", ycdo + "DrumPattern");
    store.add(pid, dc + "title", p.title, "literal");
    store.add(pid, dc + "identifier", p.pattern_id, "literal");
    store.add(pid, ycdo + "family", ycdo + p.family);
    store.add(pid, ycdo + "tempoBpm", String(p.tempo_bpm), "literal");
    store.add(pid, ycdo + "hasRhythmicRatio", RATIO_IRI(p.metric_ratio));
    store.add(pid, ycdo + "leadInstrument", ycdo + a.lead_instrument);
    store.add(pid, ycdo + "performedInCeremony", ycdo + a.ceremony);
    store.add(pid, ycdo + "occasion", a.occasion, "literal");
    store.add(pid, ycdo + "validationStatus", a.validation_status, "literal");
    if (a.orisha_id) store.add(pid, ycdo + "hasOrishaAssociation", ycdo + a.orisha_id);

    // recording
    const rid = id + "rec-" + p.pattern_id;
    store.add(pid, ycdo + "hasRecording", rid);
    store.add(rid, rdf + "type", ycdo + "Recording");
    store.add(rid, ycdo + "recordedInRegion", REGION_IRI[a.regional_variant] || ycdo + slug(a.regional_variant));
    store.add(rid, dc + "format", "audio/wav", "literal");
    store.add(rid, ycdo + "recordingUri", a.recording_uri, "literal");

    // drummer + lineage
    const did = id + "drummer-" + slug(a.source_drummer_id);
    store.add(pid, ycdo + "performedBy", did);
    store.add(did, rdf + "type", ycdo + "Drummer");
    store.add(did, rdfs + "label", a.source_drummer_id, "literal");
    store.add(did, ycdo + "belongsToLineage", ycdo + a.lineage);
  }

  return store;
}
