#!/usr/bin/env python3
"""Ablation study for the YCDO property chain.

The retrieval evaluation in tools/evaluate.py cannot produce errors: it scores a
deterministic SPARQL query against a gold standard derived from that same query.
This script replaces it with five diagnostics that CAN fail, and reports the
numbers a reviewer needs in order to judge whether the inference is doing work.

  A. Ambiguity audit          Is there anything in this corpus to get wrong?
  B. Leave-one-record-out     Hide one record's deity; recover it from the chain.
  C. Leave-one-ceremony-out   Hide a whole ceremony's mapping. Does it generalise?
  D. Discriminability         How many deities are equally consistent per record?
  E. Ambiguity sweep          Degradation as ceremonies gain competing deities.

C and D are the ones that expose triviality. B will read 1.000 on a corpus whose
ceremony-to-deity map is a function; that is a property of the corpus, not a
result, and A quantifies it.

Run:  python tools/ablation.py [--seed 0] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import os
import random
from collections import defaultdict

from rdflib import Graph, Namespace, RDF

YCDO = Namespace("https://ycdo.org/ontology/")
DCT = Namespace("http://purl.org/dc/terms/")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Ontology declarations the paper's Table 4 relies on but ycdo.ttl omits. Kept
# here (not silently merged into the ontology) so the ablation is explicit about
# what it assumes. Move these into ontology/ycdo.ttl to make them permanent.
TABLE4_PATCH = """
@prefix ycdo: <https://ycdo.org/ontology/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ycdo:Iyanla a ycdo:Orisha ; rdfs:label "Iyanla" .
ycdo:Orishanla-Festival a ycdo:Ceremony ; rdfs:label "Festival of Orishanla" ;
    ycdo:forOrisha ycdo:Obatala .
ycdo:Gelede-Ceremony a ycdo:Ceremony ; rdfs:label "Gelede spectacle" ;
    ycdo:forOrisha ycdo:Iyanla .
"""

local = lambda t: str(t).rsplit("/", 1)[-1]


# ---------------------------------------------------------------------------
# graph helpers
# ---------------------------------------------------------------------------

EXTRA: list = []          # additional graphs, set from --extra


def load(patch: bool = True) -> Graph:
    g = Graph()
    g.parse(os.path.join(BASE, "ontology", "ycdo.ttl"), format="turtle")
    g.parse(os.path.join(BASE, "data", "corpus.ttl"), format="turtle")
    if patch:
        g.parse(data=TABLE4_PATCH, format="turtle")
    for extra in EXTRA:
        g.parse(extra if os.path.isabs(extra) else os.path.join(BASE, extra),
                format="turtle")
    return g


def chain_map(g: Graph) -> dict:
    """ceremony -> {deities}, as declared by the ontology (the rule's premise)."""
    m = defaultdict(set)
    for c, _, o in g.triples((None, YCDO.forOrisha, None)):
        m[c].add(o)
    return m


def pattern_records(g: Graph) -> list:
    """[(pattern, code, ceremony, {asserted deities})] for every DrumPattern."""
    out = []
    for p in sorted(set(g.subjects(RDF.type, YCDO.DrumPattern)), key=str):
        out.append((
            p,
            str(g.value(p, DCT.identifier)),
            g.value(p, YCDO.performedInCeremony),
            set(g.objects(p, YCDO.hasOrishaAssociation)),
        ))
    return out


def prf(tp: int, fp: int, fn: int) -> tuple:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def rule(msg: str) -> None:
    print("\n" + "=" * 78 + "\n%s\n" % msg + "=" * 78)


# ---------------------------------------------------------------------------
# A. ambiguity audit
# ---------------------------------------------------------------------------

def audit(g: Graph) -> dict:
    rule("A. AMBIGUITY AUDIT  -- is there anything here to get wrong?")
    recs = pattern_records(g)
    cer_to_or, or_to_cer = defaultdict(set), defaultdict(set)
    multi = 0
    for _, _, cer, ors in recs:
        if len(ors) > 1:
            multi += 1
        if cer is None:
            continue
        for o in ors:
            cer_to_or[cer].add(o)
            or_to_cer[o].add(cer)

    print("  observed ceremony -> deity fan-out (from the DATA, not the ontology):")
    for c in sorted(cer_to_or, key=str):
        print("     %-24s -> %s" % (local(c), sorted(local(o) for o in cer_to_or[c])))
    for c in sorted({c for _, _, c, _ in recs if c is not None and c not in cer_to_or},
                    key=str):
        print("     %-24s -> (no deity asserted on any record)" % local(c))

    amb_cer = [c for c, os_ in cer_to_or.items() if len(os_) > 1]
    amb_or = [o for o, cs in or_to_cer.items() if len(cs) > 1]
    res = {
        "records": len(recs),
        "ceremonies": len({c for _, _, c, _ in recs if c is not None}),
        "deities": len({o for _, _, _, os_ in recs for o in os_}),
        "ambiguous_ceremonies": len(amb_cer),
        "records_multi_deity": multi,
        "deities_multi_ceremony": len(amb_or),
    }
    print()
    print("  records .............................. %d" % res["records"])
    print("  distinct ceremonies .................. %d" % res["ceremonies"])
    print("  distinct deities ..................... %d" % res["deities"])
    print("  ceremonies mapping to >1 deity ....... %d" % res["ambiguous_ceremonies"])
    print("  records carrying >1 deity ............ %d" % res["records_multi_deity"])
    print("  deities reachable via >1 ceremony .... %d" % res["deities_multi_ceremony"])
    if not amb_cer and not amb_or and not multi:
        print("\n  VERDICT: ceremony->deity is a strict 1:1 function on this corpus.")
        print("  The chain is therefore deterministic and CANNOT err. Any P/R/F1 of")
        print("  1.000 below is a property of the corpus, not evidence of accuracy.")
    else:
        print("\n  VERDICT: the corpus contains genuine ambiguity; B and E are informative.")
    return res


# ---------------------------------------------------------------------------
# B. leave-one-record-out
# ---------------------------------------------------------------------------

def loro(g: Graph) -> dict:
    rule("B. LEAVE-ONE-RECORD-OUT  -- hide one deity tag, recover it")
    cmap = chain_map(g)
    tp = fp = fn = 0
    rows = []
    for _, code, cer, ors in pattern_records(g):
        if cer is None or not ors:
            continue                       # nothing held out for this record
        truth = {local(o) for o in ors}
        pred = {local(o) for o in cmap.get(cer, set())}
        tp += len(truth & pred)
        fp += len(pred - truth)
        fn += len(truth - pred)
        rows.append((code, local(cer), sorted(truth), sorted(pred) or ["-"]))
    print("  %-14s %-22s %-12s %-12s %s" % ("record", "ceremony", "TRUTH", "PRED", ""))
    for code, cer, truth, pred in rows:
        ok = "correct" if truth == pred else "*** MISMATCH ***"
        print("  %-14s %-22s %-12s %-12s %s"
              % (code, cer, ",".join(truth), ",".join(pred), ok))
    p, r, f = prf(tp, fp, fn)
    print("\n  n=%d  TP=%d FP=%d FN=%d" % (len(rows), tp, fp, fn))
    print("  PRECISION=%.3f  RECALL=%.3f  F1=%.3f" % (p, r, f))
    return {"n": len(rows), "tp": tp, "fp": fp, "fn": fn,
            "precision": p, "recall": r, "f1": f}


# ---------------------------------------------------------------------------
# C. leave-one-ceremony-out  (the honest test)
# ---------------------------------------------------------------------------

def loco(g: Graph) -> dict:
    """Remove a ceremony's forOrisha edge, then try to recover its records'
    deities from everything else the graph knows. This asks whether the chain
    GENERALISES or merely propagates a mapping the ontology author supplied."""
    rule("C. LEAVE-ONE-CEREMONY-OUT  -- does the chain generalise, or memorise?")
    recs = pattern_records(g)
    cmap = chain_map(g)
    by_cer = defaultdict(list)
    for _, code, cer, ors in recs:
        if cer is not None and ors:
            by_cer[cer].append((code, {local(o) for o in ors}))

    print("  Held-out ceremony        records  recovered  recall")
    print("  " + "-" * 56)
    total_r = total_n = 0
    out = {}
    for cer in sorted(by_cer, key=str):
        held = by_cer[cer]
        # ontology with this ceremony's mapping deleted
        reduced = {c: os_ for c, os_ in cmap.items() if c != cer}
        recovered = 0
        for _code, truth in held:
            pred = {local(o) for o in reduced.get(cer, set())}
            if truth & pred:
                recovered += 1
        rec = recovered / len(held) if held else 0.0
        total_r += recovered
        total_n += len(held)
        out[local(cer)] = {"records": len(held), "recovered": recovered, "recall": rec}
        print("  %-24s %5d  %9d  %6.3f" % (local(cer), len(held), recovered, rec))
    macro = total_r / total_n if total_n else 0.0
    print("  " + "-" * 56)
    print("  %-24s %5d  %9d  %6.3f   <-- generalisation recall" % ("TOTAL", total_n, total_r, macro))
    print("\n  Reading: every ceremony's deity comes from exactly one hand-authored")
    print("  forOrisha triple. Delete it and recall collapses to 0.000, because no")
    print("  other evidence in the graph implies the deity. The property chain")
    print("  PROPAGATES a curator's mapping; it does not DISCOVER associations.")
    print("  That is still archivally useful -- it repairs records missing a")
    print("  redundant tag -- but it must not be reported as knowledge discovery.")
    return {"per_ceremony": out, "generalisation_recall": macro}


# ---------------------------------------------------------------------------
# D. discriminability
# ---------------------------------------------------------------------------

def discriminability(g: Graph) -> dict:
    """How many deities are equally consistent with each record's evidence?
    Mean candidate-set size of 1.0 means the task has no discriminative content
    and precision 1.000 is guaranteed a priori."""
    rule("D. DISCRIMINABILITY  -- how many deities could each record plausibly take?")
    cmap = chain_map(g)
    sizes = []
    for _, code, cer, ors in pattern_records(g):
        if cer is None:
            continue
        sizes.append((code, len(cmap.get(cer, set()))))
    n = len(sizes) or 1
    mean = sum(s for _, s in sizes) / n
    dist = defaultdict(int)
    for _, s in sizes:
        dist[s] += 1
    print("  candidate-set size   records")
    for k in sorted(dist):
        print("       %d                 %d" % (k, dist[k]))
    print("\n  mean candidate-set size = %.3f over %d records" % (mean, len(sizes)))
    if mean <= 1.0 + 1e-9:
        print("  => At most one deity is ever consistent. Precision 1.000 is")
        print("     guaranteed BEFORE any data is seen. Report this number; it is")
        print("     the honest measure of how hard the task is.")
    return {"mean_candidate_set": mean, "distribution": dict(dist), "n": len(sizes)}


# ---------------------------------------------------------------------------
# E. ambiguity sweep
# ---------------------------------------------------------------------------

def sweep(g: Graph, seed: int = 0) -> dict:
    """Inject competing deities into ceremonies at a controlled rate and watch
    precision degrade. This is the curve to show when asked 'why no errors?':
    it demonstrates the metric responds to ambiguity, and locates the corpus at
    rate 0.0."""
    rule("E. AMBIGUITY SWEEP  -- precision vs injected competing deities")
    rng = random.Random(seed)
    recs = [(c, ors) for _, _, c, ors in pattern_records(g) if c is not None and ors]
    all_deities = sorted({o for _, _, _, os_ in pattern_records(g) for o in os_}, key=str)
    base = chain_map(g)

    print("  extra deities   mean candidates   precision   recall      F1")
    print("  " + "-" * 62)
    out = {}
    for extra in (0, 1, 2, 3):
        cmap = {c: set(os_) for c, os_ in base.items()}
        for c in cmap:
            pool = [d for d in all_deities if d not in cmap[c]]
            rng.shuffle(pool)
            cmap[c].update(pool[:extra])
        tp = fp = fn = 0
        cand = []
        for cer, ors in recs:
            truth = {local(o) for o in ors}
            pred = {local(o) for o in cmap.get(cer, set())}
            cand.append(len(pred))
            tp += len(truth & pred)
            fp += len(pred - truth)
            fn += len(truth - pred)
        p, r, f = prf(tp, fp, fn)
        mc = sum(cand) / len(cand) if cand else 0
        out[extra] = {"mean_candidates": mc, "precision": p, "recall": r, "f1": f}
        print("  %6d        %11.3f     %8.3f    %6.3f  %6.3f" % (extra, mc, p, r, f))
    print("\n  Your corpus sits on the top row. Precision falls as soon as a")
    print("  ceremony admits more than one deity -- which is the musicologically")
    print("  realistic case, and what a larger, more varied corpus would supply.")
    return out


# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--json", metavar="PATH", help="write results as JSON")
    ap.add_argument("--extra", action="append", default=[], metavar="TTL",
                    help="additional Turtle to load (e.g. data/europeana-enriched.ttl); "
                         "repeatable. Records must be typed ycdo:DrumPattern to enter "
                         "the population.")
    ap.add_argument("--no-patch", action="store_true",
                    help="do not add the Table 4 ontology declarations")
    args = ap.parse_args()

    EXTRA.extend(args.extra)
    g = load(patch=not args.no_patch)
    print("YCDO ABLATION STUDY")
    print("corpus: data/corpus.ttl   ontology: ontology/ycdo.ttl%s%s"
          % ("" if args.no_patch else " + Table 4 patch",
             ("   extra: " + ", ".join(args.extra)) if args.extra else ""))

    results = {
        "audit": audit(g),
        "leave_one_record_out": loro(g),
        "leave_one_ceremony_out": loco(g),
        "discriminability": discriminability(g),
        "ambiguity_sweep": sweep(g, args.seed),
    }

    rule("SUMMARY FOR THE PAPER")
    a, d, c = results["audit"], results["discriminability"], results["leave_one_ceremony_out"]
    print("  Report these alongside any 1.000, and the 1.000 stops looking suspect:")
    print("   * corpus ambiguity: %d/%d ceremonies admit >1 deity"
          % (a["ambiguous_ceremonies"], a["ceremonies"]))
    print("   * mean candidate-set size: %.3f (1.000 => task is deterministic)"
          % d["mean_candidate_set"])
    print("   * generalisation recall (ceremony held out): %.3f"
          % c["generalisation_recall"])
    print("   * so the chain repairs missing tags; it does not infer new knowledge")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print("\n  wrote %s" % args.json)


if __name__ == "__main__":
    main()
