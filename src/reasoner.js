// reasoner.js
// A small forward-chaining reasoner. It materialises:
//   (1) owl:inverseOf          : (s p o) => (o q s)
//   (2) rdfs:subPropertyOf     : (s p o) => (s q o)
//   (3) ceremony association   : (pat performedInCeremony c) & (c forOrisha k)
//                                => (pat hasOrishaAssociation k)
// Inferred triples are flagged so the search layer can switch them on or off.

import { NS } from "./store.js";
const { ycdo, owl, rdfs } = NS;

export function reason(store) {
  // gather TBox rules
  const inverses = [];
  for (const t of store.match(null, owl + "inverseOf", null)) {
    inverses.push([t.s, t.o]);
    inverses.push([t.o, t.s]);
  }
  const subProps = store.match(null, rdfs + "subPropertyOf", null).map((t) => [t.s, t.o]);

  let changed = true;
  let guard = 0;
  while (changed && guard < 20) {
    changed = false;
    guard += 1;

    for (const [p, q] of inverses) {
      for (const t of store.match(null, p, null)) {
        if (t.oType !== "iri") continue;
        if (store.add(t.o, q, t.s, "iri", true)) changed = true;
      }
    }

    for (const [p, q] of subProps) {
      for (const t of store.match(null, p, null)) {
        if (store.add(t.s, q, t.o, t.oType, true)) changed = true;
      }
    }

    // ceremony -> orisha expansion
    for (const t of store.match(null, ycdo + "performedInCeremony", null)) {
      const pat = t.s, cer = t.o;
      for (const ot of store.match(cer, ycdo + "forOrisha", null)) {
        if (store.add(pat, ycdo + "hasOrishaAssociation", ot.o, "iri", true)) changed = true;
      }
    }
  }
  return store;
}
