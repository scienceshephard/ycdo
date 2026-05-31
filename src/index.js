// index.js — the framework-independent semantic core.
import { readFileSync } from "node:fs";
import { buildKnowledgeGraph } from "./graph.js";
import { reason } from "./reasoner.js";
import { buildIndex, search, FACETS } from "./search.js";
import { runSparql } from "./sparql.js";
import { evaluate, evaluateQuestion } from "./metrics.js";

export function loadCore({ ttlPath, corpusPath, goldPath }) {
  const ttl = readFileSync(ttlPath, "utf8");
  const corpus = JSON.parse(readFileSync(corpusPath, "utf8"));
  const gold = goldPath ? JSON.parse(readFileSync(goldPath, "utf8")) : { competency_questions: [] };

  const store = buildKnowledgeGraph(ttl, corpus);
  reason(store);
  const index = buildIndex(store);

  return {
    store,
    index,
    gold,
    facets: FACETS,
    search: (q) => search(index, q),
    sparql: (q) => runSparql(store, q),
    evaluate: () => evaluate(index, gold),
    stats: {
      patterns: index.length,
      triples: store.size,
      asserted: store.assertedSize,
      inferred: store.inferredSize,
    },
  };
}

export { buildKnowledgeGraph, reason, buildIndex, search, runSparql, evaluate, evaluateQuestion, FACETS };
