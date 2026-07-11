// search.js — faceted search and retrieval evaluation over the pattern index.
// The index itself is built from the Fuseki endpoint (see fuseki.js); nothing
// here touches RDF. The `expand` flag selects between the asserted-only and
// asserted-plus-inferred Orisha values that Fuseki produced, which is the
// ontology-based query expansion described in the paper. The search and
// scoring logic is ported unchanged from the retired hand-built core so the
// evaluation numbers stay comparable.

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

// ---------------------------------------------------------------------------
// Information-retrieval evaluation: precision, recall, F1, average precision
// and competency-question coverage against the curator gold standard.
// ---------------------------------------------------------------------------

function prf(retrieved, relevantSet) {
  let tp = 0;
  for (const r of retrieved) if (relevantSet.has(r)) tp += 1;
  const precision = retrieved.length ? tp / retrieved.length : (relevantSet.size === 0 ? 1 : 0);
  const recall = relevantSet.size ? tp / relevantSet.size : 1;
  const f1 = precision + recall ? (2 * precision * recall) / (precision + recall) : 0;
  return { precision, recall, f1, tp, retrieved: retrieved.length, relevant: relevantSet.size };
}

// average precision over an ordered list
function averagePrecision(ordered, relevantSet) {
  let hits = 0, sum = 0;
  ordered.forEach((idv, k) => {
    if (relevantSet.has(idv)) { hits += 1; sum += hits / (k + 1); }
  });
  return relevantSet.size ? sum / relevantSet.size : 1;
}

// Run one competency question through the live search and score it.
export function evaluateQuestion(index, cq) {
  const relevantSet = new Set(cq.relevant);
  const res = search(index, cq.query);
  const retrievedCodes = res.results.map((r) => r.code);
  const orderedCodes = res.results.slice().sort((a, b) => (a.code || "").localeCompare(b.code || "")).map((r) => r.code);
  const score = prf(retrievedCodes, relevantSet);
  return {
    id: cq.id,
    question: cq.question,
    sparql: cq.sparql || null,
    ...score,
    ap: averagePrecision(orderedCodes, relevantSet),
    retrievedCodes,
  };
}

export function evaluate(index, goldStandard, opts = {}) {
  const perQuestion = goldStandard.competency_questions.map((cq) => {
    const q = opts.forceExpand === undefined
      ? cq
      : { ...cq, query: { ...cq.query, expand: opts.forceExpand } };
    return evaluateQuestion(index, q);
  });
  const n = perQuestion.length || 1;
  const mean = (k) => perQuestion.reduce((s, q) => s + q[k], 0) / n;
  const macro = {
    precision: mean("precision"),
    recall: mean("recall"),
    f1: mean("f1"),
    map: mean("ap"),
    coverage: perQuestion.filter((q) => q.recall >= 0.999).length / n,
    questions: perQuestion.length,
  };
  return { macro, perQuestion };
}
