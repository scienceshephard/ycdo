// metrics.js
// Information-retrieval evaluation: precision, recall, F1, average precision and
// competency-question coverage, computed against a curator gold standard.

import { search } from "./search.js";

function prf(retrieved, relevantSet) {
  const retSet = new Set(retrieved);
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
