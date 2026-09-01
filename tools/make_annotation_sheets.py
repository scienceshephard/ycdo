#!/usr/bin/env python3
"""Generate blind relevance-judgement sheets for independent annotators.

The current gold standard in ontology/gold-standard.json was derived from the
system's own query output, so precision and recall are 1.000 by construction.
This script builds the input for an EXTERNAL gold standard: for each competency
question, every candidate record is presented to each annotator in randomised
order, stripped of any field the system would use to answer that question.

One CSV per annotator. They fill the `relevant` column with 1 / 0 / ? only.

Run:
    python tools/make_annotation_sheets.py --annotators 3 --out annotation/
    # ... annotators complete the CSVs, then:
    python tools/agreement.py annotation/*.csv --out ontology/gold-standard-real.json
"""
from __future__ import annotations

import argparse
import csv
import os
import random

from rdflib import Graph, Namespace, RDF

YCDO = Namespace("https://ycdo.org/ontology/")
DCT = Namespace("http://purl.org/dc/terms/")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

local = lambda t: str(t).rsplit("/", 1)[-1] if t is not None else ""

# The six competency questions, with the field that must be BLINDED for each so
# the annotator cannot simply read off the answer the system would give.
QUESTIONS = [
    ("CQ1", "Is this recording associated with the Orisha Sango?", ["orisha"]),
    ("CQ2", "Is this a ternary-rhythm recording made in Pobe?", ["ratio", "region"]),
    ("CQ3", "Does this recording feature the iya ilu as lead instrument?", ["instrument"]),
    ("CQ4", "Is this recording performed in the Egungun masquerade?", ["ceremony"]),
    ("CQ5", "Is this recording associated with Obatala (Orishanla)?", ["orisha"]),
    ("CQ6", "Is this recording connected to Ifa divination (Orunmila)?", ["orisha"]),
]

# Fields shown to annotators. `source` (the liner-note citation) is the primary
# evidence: it is what a human curator would actually read.
FIELDS = ["code", "title", "family", "ceremony", "instrument", "ratio", "region",
          "occasion", "source"]


def records(g: Graph) -> list:
    out = []
    for p in sorted(set(g.subjects(RDF.type, YCDO.DrumPattern)), key=str):
        rec = g.value(p, YCDO.hasRecording)
        out.append({
            "code": str(g.value(p, DCT.identifier)),
            "title": str(g.value(p, DCT.title) or ""),
            "family": local(g.value(p, YCDO.family)),
            "ceremony": local(g.value(p, YCDO.performedInCeremony)),
            "instrument": local(g.value(p, YCDO.leadInstrument)),
            "ratio": local(g.value(p, YCDO.hasRhythmicRatio)),
            "orisha": ",".join(sorted(local(o) for o in g.objects(p, YCDO.hasOrishaAssociation))),
            "occasion": str(g.value(p, YCDO.occasion) or ""),
            "region": local(g.value(rec, YCDO.recordedInRegion)) if rec else "",
            "source": str(g.value(rec, DCT.source) or "") if rec else "",
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--annotators", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(BASE, "annotation"))
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    g = Graph()
    g.parse(os.path.join(BASE, "ontology", "ycdo.ttl"), format="turtle")
    g.parse(os.path.join(BASE, "data", "corpus.ttl"), format="turtle")
    recs = records(g)
    os.makedirs(args.out, exist_ok=True)

    for a in range(1, args.annotators + 1):
        rng = random.Random(args.seed + a)     # different order per annotator
        path = os.path.join(args.out, "annotator%d.csv" % a)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["cq", "question", "relevant"] + FIELDS + ["notes"])
            for cq, question, blind in QUESTIONS:
                shuffled = recs[:]
                rng.shuffle(shuffled)
                for r in shuffled:
                    row = []
                    for f in FIELDS:
                        row.append("[withheld]" if f in blind else r.get(f, ""))
                    w.writerow([cq, question, ""] + row + [""])
        print("wrote %s  (%d rows)" % (path, len(QUESTIONS) * len(recs)))

    readme = os.path.join(args.out, "INSTRUCTIONS.md")
    with open(readme, "w", encoding="utf-8") as fh:
        fh.write("""# Relevance judgement instructions

You are helping build an independent gold standard for a Yoruba drum archive
retrieval system. Please work alone and do not discuss your judgements with the
other annotators until all sheets are returned.

Open your CSV (`annotatorN.csv`). Each row is one archival recording paired with
one question. Fill only the **`relevant`** column:

| value | meaning |
| --- | --- |
| `1` | the recording IS relevant to the question |
| `0` | the recording is NOT relevant |
| `?` | the documentation is insufficient to decide |

Please:

* Judge from the evidence shown, above all the **`source`** column, which quotes
  the published liner notes.
* Some columns read `[withheld]`. That is deliberate: for that question the field
  would give the answer away. Judge without it.
* Use `?` freely. A high `?` rate is a finding about the archive's documentation,
  not a failure on your part.
* Add anything contestable to `notes` -- especially where a ceremony could
  reasonably involve more than one Orisha. Those cases matter most.
* Do not consult the retrieval system.

Return the completed CSV unchanged apart from `relevant` and `notes`.
""")
    print("wrote %s" % readme)
    print("\nNext: annotators complete the CSVs, then run tools/agreement.py")


if __name__ == "__main__":
    main()
