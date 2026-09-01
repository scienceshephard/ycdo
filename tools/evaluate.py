#!/usr/bin/env python3
"""Validate the migrated YCDO engine on a standard stack and reproduce the
evaluation.

Pipeline:
  1. Load ontology (ycdo.ttl) + corpus (corpus.ttl) into rdflib.
  2. Materialise inferences with owlrl OWL 2 RL (the same family of rule-based
     reasoning Apache Jena Fuseki performs). This fires inverseOf,
     subPropertyOf, and the hasOrishaAssociation property chain.
  3. Confirm the property chain inferred the Orisha for ceremony-only patterns.
  4. Run every competency question as real SPARQL against the asserted-only
     graph (keyword baseline) and the reasoned graph (semantic), scoring both
     against the curator gold standard.

Run: python tools/evaluate.py
"""
import copy
import json
import os

import rdflib
from rdflib import Graph
import owlrl

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIXES = """
PREFIX ycdo: <https://ycdo.org/ontology/>
PREFIX id:   <https://ycdo.org/id/>
PREFIX dct:  <http://purl.org/dc/terms/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

# Competency questions as standard SPARQL. Each selects the pattern identifier.
CQ_SPARQL = {
    "CQ1": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:hasOrishaAssociation ycdo:Sango . }""",
    "CQ2": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:hasRhythmicRatio ycdo:Ratio-Ternary ;
           ycdo:hasRecording ?r . ?r ycdo:recordedInRegion ycdo:Pobe . }""",
    "CQ3": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:leadInstrument ycdo:iya-ilu . }""",
    "CQ4": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:performedInCeremony ycdo:Egungun-Masquerade . }""",
    "CQ5": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:hasOrishaAssociation ycdo:Obatala . }""",
    "CQ6": """SELECT ?code WHERE {
        ?p a ycdo:DrumPattern ; dct:identifier ?code ;
           ycdo:hasOrishaAssociation ycdo:Orunmila . }""",
}


def run(graph, sparql):
    rows = graph.query(PREFIXES + sparql)
    return sorted({str(r["code"]) for r in rows})


def prf(retrieved, relevant):
    ret, rel = set(retrieved), set(relevant)
    tp = len(ret & rel)
    p = tp / len(ret) if ret else (1.0 if not rel else 0.0)
    r = tp / len(rel) if rel else 1.0
    f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
    return p, r, f1, tp


def average_precision(ordered, relevant):
    rel = set(relevant)
    if not rel:
        return 1.0
    hits, s = 0, 0.0
    for k, code in enumerate(ordered, start=1):
        if code in rel:
            hits += 1
            s += hits / k
    return s / len(rel)


def evaluate(graph, gold):
    rows = []
    macro = {"p": 0, "r": 0, "f1": 0, "ap": 0, "cov": 0}
    for cq in gold["competency_questions"]:
        relevant = cq["relevant"]
        retrieved = run(graph, CQ_SPARQL[cq["id"]])
        p, r, f1, tp = prf(retrieved, relevant)
        ap = average_precision(retrieved, relevant)
        rows.append((cq["id"], p, r, f1, ap, len(retrieved), len(relevant), tp))
        macro["p"] += p; macro["r"] += r; macro["f1"] += f1; macro["ap"] += ap
        macro["cov"] += 1 if r >= 0.999 else 0
    n = len(gold["competency_questions"])
    for k in macro:
        macro[k] /= n
    return rows, macro


def main():
    onto = Graph().parse(os.path.join(BASE, "ontology", "ycdo.ttl"), format="turtle")
    data = Graph().parse(os.path.join(BASE, "data", "corpus.ttl"), format="turtle")

    asserted = Graph()
    for t in onto:
        asserted.add(t)
    for t in data:
        asserted.add(t)
    n_asserted = len(asserted)

    reasoned = copy.deepcopy(asserted)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(reasoned)
    n_reasoned = len(reasoned)

    print("Triples asserted: %d   after OWL 2 RL reasoning: %d   inferred: %d"
          % (n_asserted, n_reasoned, n_reasoned - n_asserted))

    # Proof: property chain inferred an Orisha the catalogue never tagged.
    YCDO = rdflib.Namespace("https://ycdo.org/ontology/")
    DCT = rdflib.Namespace("http://purl.org/dc/terms/")
    RDF = rdflib.RDF
    print("\nProperty-chain inferences (pattern -> Orisha NOT directly tagged):")
    for subj in sorted(asserted.subjects(RDF.type, YCDO.DrumPattern)):
        asserted_orisha = set(asserted.objects(subj, YCDO.hasOrishaAssociation))
        reasoned_orisha = set(reasoned.objects(subj, YCDO.hasOrishaAssociation))
        inferred = reasoned_orisha - asserted_orisha
        if not inferred:
            continue
        code = asserted.value(subj, DCT.identifier)
        names = ", ".join(sorted(str(o).split("/")[-1] for o in inferred))
        print("  %s  asserted=%d  inferred-> %s"
              % (code, len(asserted_orisha), names))

    # Prefer the real-corpus gold standard (Folkways identifiers). The original
    # gold-standard.json lists DP-1xxx codes from the retired synthetic corpus and
    # shares no identifiers with data/corpus.ttl, which scored every question 0.000.
    real = os.path.join(BASE, "ontology", "gold-standard-real.json")
    path = real if os.path.exists(real) else os.path.join(BASE, "ontology", "gold-standard.json")
    gold = json.load(open(path, encoding="utf-8"))
    print("\nGold standard: %s" % os.path.basename(path))
    if gold.get("_provenance"):
        print("  NOTE: %s" % gold["_provenance"].split(". ")[1].strip() + ".")

    print("\n=== Keyword baseline (asserted only, NO reasoning) ===")
    rows_k, macro_k = evaluate(asserted, gold)
    for row in rows_k:
        print("  %s  P=%.3f R=%.3f F1=%.3f AP=%.3f  ret=%d rel=%d tp=%d" % row)
    print("  MACRO  P=%.3f R=%.3f F1=%.3f MAP=%.3f cov=%.3f"
          % (macro_k["p"], macro_k["r"], macro_k["f1"], macro_k["ap"], macro_k["cov"]))

    print("\n=== Semantic (OWL 2 reasoning + SPARQL) ===")
    rows_s, macro_s = evaluate(reasoned, gold)
    for row in rows_s:
        print("  %s  P=%.3f R=%.3f F1=%.3f AP=%.3f  ret=%d rel=%d tp=%d" % row)
    print("  MACRO  P=%.3f R=%.3f F1=%.3f MAP=%.3f cov=%.3f"
          % (macro_s["p"], macro_s["r"], macro_s["f1"], macro_s["ap"], macro_s["cov"]))


if __name__ == "__main__":
    main()
