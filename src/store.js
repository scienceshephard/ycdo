// store.js
// A small in-memory RDF triple store. Triples are {s, p, o, oType, inferred}.
// Matching treats null as a wildcard. Indexed by subject and predicate.

export const NS = {
  ycdo: "https://ycdo.org/ontology/",
  id: "https://ycdo.org/id/",
  dc: "http://purl.org/dc/terms/",
  rdf: "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
  rdfs: "http://www.w3.org/2000/01/rdf-schema#",
  owl: "http://www.w3.org/2002/07/owl#",
};

export class TripleStore {
  constructor() {
    this.triples = [];
    this.bySubject = new Map();
    this.byPredicate = new Map();
    this.seen = new Set();
  }

  _key(t) { return `${t.s}|${t.p}|${t.o}|${t.oType}`; }

  add(s, p, o, oType = "iri", inferred = false) {
    const t = { s, p, o, oType, inferred };
    const k = this._key(t);
    if (this.seen.has(k)) return false;
    this.seen.add(k);
    this.triples.push(t);
    if (!this.bySubject.has(s)) this.bySubject.set(s, []);
    this.bySubject.get(s).push(t);
    if (!this.byPredicate.has(p)) this.byPredicate.set(p, []);
    this.byPredicate.get(p).push(t);
    return true;
  }

  // match(s, p, o) — any argument may be null (wildcard). Returns triples.
  match(s = null, p = null, o = null) {
    let candidates;
    if (s !== null && this.bySubject.has(s)) candidates = this.bySubject.get(s);
    else if (p !== null && this.byPredicate.has(p)) candidates = this.byPredicate.get(p);
    else candidates = this.triples;
    return candidates.filter(
      (t) => (s === null || t.s === s) && (p === null || t.p === p) && (o === null || t.o === o)
    );
  }

  // convenience: object IRIs/literals for (subject, predicate)
  objects(s, p, { includeInferred = true } = {}) {
    return this.match(s, p, null)
      .filter((t) => includeInferred || !t.inferred)
      .map((t) => t.o);
  }

  subjects(p, o) { return this.match(null, p, o).map((t) => t.s); }

  one(s, p) { const m = this.match(s, p, null); return m.length ? m[0].o : null; }

  get size() { return this.triples.length; }
  get assertedSize() { return this.triples.filter((t) => !t.inferred).length; }
  get inferredSize() { return this.triples.filter((t) => t.inferred).length; }
}
