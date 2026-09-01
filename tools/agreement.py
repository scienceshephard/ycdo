#!/usr/bin/env python3
"""Score inter-annotator agreement and build an independent gold standard.

Reads the completed sheets from tools/make_annotation_sheets.py, reports Fleiss'
kappa per competency question (and Cohen's kappa for each annotator pair when
there are exactly two), then emits a gold standard from majority consensus.

Because the consensus is external to the system, the resulting precision and
recall can be -- and normally will be -- below 1.000.

Run:
    python tools/agreement.py annotation/*.csv --out ontology/gold-standard-real.json
"""
from __future__ import annotations

import argparse
import csv
import glob
import itertools
import json
import os
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABELS = ["1", "0", "?"]


def read(paths: list) -> dict:
    """{(cq, code): {annotator: label}}"""
    data = defaultdict(dict)
    for path in paths:
        name = os.path.splitext(os.path.basename(path))[0]
        with open(path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                lab = (row.get("relevant") or "").strip()
                if lab in LABELS:
                    data[(row["cq"], row["code"])][name] = lab
    return data


def fleiss_kappa(items: list) -> float:
    """items: list of dicts {label: count}. Returns Fleiss' kappa."""
    items = [c for c in items if sum(c.values()) >= 2]
    if not items:
        return float("nan")
    # general (unequal n) form: mean per-item agreement vs chance
    p_bar = 0.0
    for c in items:
        ni = sum(c.values())
        if ni < 2:
            continue
        p_bar += (sum(v * v for v in c.values()) - ni) / (ni * (ni - 1))
    p_bar /= len(items)
    total = sum(sum(c.values()) for c in items)
    p_e = sum((sum(c.get(l, 0) for c in items) / total) ** 2 for l in LABELS)
    return (p_bar - p_e) / (1 - p_e) if p_e < 1 else float("nan")


def cohen_kappa(pairs: list) -> float:
    """pairs: list of (label_a, label_b)."""
    if not pairs:
        return float("nan")
    n = len(pairs)
    po = sum(1 for a, b in pairs if a == b) / n
    pe = 0.0
    for l in LABELS:
        pa = sum(1 for a, _ in pairs if a == l) / n
        pb = sum(1 for _, b in pairs if b == l) / n
        pe += pa * pb
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def interpret(k: float) -> str:
    if k != k:
        return "n/a"
    for thr, word in ((0.81, "almost perfect"), (0.61, "substantial"),
                      (0.41, "moderate"), (0.21, "fair"), (0.0, "slight")):
        if k >= thr:
            return word
    return "poor (worse than chance)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sheets", nargs="+", help="completed annotator CSVs (globs ok)")
    ap.add_argument("--out", help="write consensus gold standard JSON here")
    ap.add_argument("--min-agree", type=float, default=0.5,
                    help="fraction of annotators voting '1' to call a record relevant")
    args = ap.parse_args()

    paths = sorted({p for s in args.sheets for p in glob.glob(s)})
    if not paths:
        raise SystemExit("no sheets matched")
    data = read(paths)
    if not data:
        raise SystemExit("sheets contain no completed judgements "
                         "(the `relevant` column is empty)")

    annotators = sorted({a for v in data.values() for a in v})
    print("annotators: %s" % ", ".join(annotators))
    print("judged cells: %d\n" % sum(len(v) for v in data.values()))

    by_cq = defaultdict(list)
    for (cq, _code), votes in data.items():
        by_cq[cq].append(votes)

    print("  CQ    items  Fleiss k   agreement        '?' rate")
    print("  " + "-" * 58)
    for cq in sorted(by_cq):
        votes = by_cq[cq]
        counts = []
        q = tot = 0
        for v in votes:
            c = defaultdict(int)
            for lab in v.values():
                c[lab] += 1
                tot += 1
                q += lab == "?"
            counts.append(dict(c))
        k = fleiss_kappa(counts)
        print("  %-5s %5d  %8s   %-16s %.3f"
              % (cq, len(votes), ("%.3f" % k) if k == k else "n/a",
                 interpret(k), q / tot if tot else 0))

    allcounts = [dict((l, sum(1 for x in v.values() if x == l)) for l in LABELS)
                 for v in data.values()]
    k_all = fleiss_kappa(allcounts)
    print("  " + "-" * 58)
    print("  OVERALL Fleiss k = %s (%s)"
          % (("%.3f" % k_all) if k_all == k_all else "n/a", interpret(k_all)))

    if len(annotators) >= 2:
        print("\n  pairwise Cohen's k:")
        for a, b in itertools.combinations(annotators, 2):
            pairs = [(v[a], v[b]) for v in data.values() if a in v and b in v]
            k = cohen_kappa(pairs)
            print("    %-14s vs %-14s %s (n=%d)"
                  % (a, b, ("%.3f" % k) if k == k else "n/a", len(pairs)))

    # consensus gold standard
    gold = defaultdict(list)
    contested = 0
    for (cq, code), votes in sorted(data.items()):
        yes = sum(1 for l in votes.values() if l == "1")
        n = len(votes)
        if n and yes / n > args.min_agree:
            gold[cq].append(code)
        if n > 1 and 0 < yes < n:
            contested += 1
    print("\n  consensus relevant sets: %s"
          % {cq: len(v) for cq, v in sorted(gold.items())})
    print("  contested cells (annotators disagreed): %d" % contested)
    print("  => these are the cells where the system can now be measurably WRONG")

    if args.out:
        payload = {"competency_questions": [
            {"id": cq, "relevant": sorted(gold[cq]),
             "annotators": annotators, "source": "independent consensus"}
            for cq in sorted(gold)]}
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        print("\n  wrote %s" % args.out)


if __name__ == "__main__":
    main()
