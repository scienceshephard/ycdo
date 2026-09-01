#!/usr/bin/env python3
"""Stress-test the YCDO ontology against Europeana records it was not built for.

YCDO was authored around two Folkways albums whose liner notes happen to name a
ceremony, a lead instrument and a rhythmic ratio. Europeana is a general cultural
heritage aggregator whose Yoruba holdings are mostly museum objects and
photographs described in German, Dutch or French. Pointing one at the other
measures how much of the ontology survives contact with foreign metadata.

The script reports, per YCDO property, how many fetched records can populate it;
lists the vocabulary terms that would have to be minted; and writes the mappable
subset as Turtle so it can be loaded alongside data/corpus.ttl.

Europeana's EDM is CIDOC CRM aligned, so this doubles as evidence for the
interoperability claim in the paper.

Run:
    python tools/europeana_probe.py --rows 100 --out data/europeana.ttl
    # a personal key raises the rate limit: --wskey YOURKEY
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.europeana.eu/record/v2/search.json"

# YCDO properties, and whether Europeana's EDM can supply them at all.
YCDO_PROPS = [
    ("dct:title",                 "title"),
    ("dct:identifier",            "id"),
    ("dct:source",                "dataProvider"),
    ("ycdo:recordingUri",         "edmIsShownAt"),
    ("ycdo:recordedInRegion",     "dctermsSpatial/country"),
    ("ycdo:family",               "-- no EDM equivalent"),
    ("ycdo:leadInstrument",       "-- no EDM equivalent"),
    ("ycdo:performedInCeremony",  "-- no EDM equivalent"),
    ("ycdo:hasOrishaAssociation", "-- no EDM equivalent"),
    ("ycdo:hasRhythmicRatio",     "-- no EDM equivalent"),
    ("ycdo:tempoBpm",             "-- no EDM equivalent"),
    ("ycdo:performedBy",          "dcContributor (unreliable)"),
    ("ycdo:validationStatus",     "-- no EDM equivalent"),
]

# Terms YCDO already knows, used to see whether free text mentions them at all.
KNOWN_ORISHA = ["Sango", "Ogun", "Osun", "Yemoja", "Obatala", "Egungun", "Oya",
                "Orunmila", "Eshu", "Iyanla"]
KNOWN_INSTR = ["iya-ilu", "omele", "gangan", "gudugudu", "kerikeri", "bata",
               "dundun", "igbin", "agere", "ipese", "gelede"]


def fetch(wskey: str, query: str, rows: int) -> list:
    items, cursor, got = [], "*", 0
    while got < rows:
        page = min(100, rows - got)
        url = API + "?" + urllib.parse.urlencode({
            "wskey": wskey, "query": query, "rows": page,
            "profile": "rich", "cursor": cursor})
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                d = json.load(r)
        except Exception as e:                       # noqa: BLE001
            print("  ! request failed: %s" % e)
            break
        if not d.get("success"):
            print("  ! api error: %s" % d.get("error"))
            break
        batch = d.get("items", [])
        if not batch:
            break
        items += batch
        got += len(batch)
        cursor = d.get("nextCursor")
        if not cursor:
            break
    return items


first = lambda v: (v[0] if isinstance(v, list) and v else v) or ""
slug = lambda s: re.sub(r"[^A-Za-z0-9]+", "-", str(s)).strip("-")


def esc(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wskey", default=os.environ.get("EUROPEANA_KEY", "api2demo"))
    ap.add_argument("--query", default="yoruba AND (drum OR music OR drumming)")
    ap.add_argument("--rows", type=int, default=100)
    ap.add_argument("--out", help="write mappable subset as Turtle")
    args = ap.parse_args()

    print("EUROPEANA -> YCDO STRESS TEST")
    print("query: %s\nkey:   %s\n" % (args.query, args.wskey))
    items = fetch(args.wskey, args.query, args.rows)
    if not items:
        raise SystemExit("no records fetched")
    n = len(items)
    print("fetched %d records\n" % n)

    # ---- what KIND of thing are these? -----------------------------------
    print("=" * 74)
    print("1. WHAT THE RECORDS ACTUALLY ARE")
    print("=" * 74)
    for label, key in (("type", "type"), ("country", "country"),
                       ("language", "language"), ("provider", "provider")):
        c = Counter(first(i.get(key)) for i in items)
        print("  %-9s %s" % (label, dict(c.most_common(6))))
    sound = sum(1 for i in items if first(i.get("type")) == "SOUND")
    print("\n  SOUND recordings ......... %d / %d (%.0f%%)" % (sound, n, 100 * sound / n))
    print("  non-audio (images/text) .. %d / %d  <- the ontology models AUDIO patterns"
          % (n - sound, n))

    # ---- per-property coverage -------------------------------------------
    print("\n" + "=" * 74)
    print("2. YCDO PROPERTY COVERAGE  -- can these records populate the ontology?")
    print("=" * 74)
    print("  %-28s %-30s %s" % ("YCDO property", "EDM source", "populated"))
    print("  " + "-" * 70)
    cov = {}
    for prop, src in YCDO_PROPS:
        if src.startswith("--"):
            got = 0
        elif "/" in src:
            got = sum(1 for i in items
                      if first(i.get("dctermsSpatial")) or first(i.get("country")))
        else:
            got = sum(1 for i in items if first(i.get(src)))
        cov[prop] = got
        bar = "%d/%d" % (got, n)
        print("  %-28s %-30s %-8s %s" % (prop, src, bar,
                                         "" if got else "<- EMPTY"))
    empty = [p for p, g in cov.items() if not g]
    print("\n  %d of %d YCDO properties cannot be populated at all: %s"
          % (len(empty), len(cov), ", ".join(p.split(':')[1] for p in empty)))

    # ---- does the free text even mention YCDO vocabulary? -----------------
    print("\n" + "=" * 74)
    print("3. DOES THE FREE TEXT MENTION YCDO VOCABULARY?")
    print("=" * 74)
    def flat(v):
        """EDM fields mix strings, lists and {lang: [values]} dicts."""
        out = []
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, list):
            for x in v:
                out += flat(x)
        elif isinstance(v, dict):
            for x in v.values():
                out += flat(x)
        return out

    blob = []
    for i in items:
        blob += flat(i.get("title")) + flat(i.get("dcDescription"))
        blob += flat(i.get("edmConceptLabel")) + flat(i.get("dcSubject"))
    hay = " | ".join(blob).lower()
    hits_o = {t: hay.count(t.lower()) for t in KNOWN_ORISHA if hay.count(t.lower())}
    hits_i = {t: hay.count(t.lower()) for t in KNOWN_INSTR if hay.count(t.lower())}
    print("  Orisha mentioned ....... %s" % (hits_o or "NONE"))
    print("  Instruments mentioned .. %s" % (hits_i or "NONE"))
    if not hits_o:
        print("\n  No Orisha is named anywhere in %d records. The property chain has" % n)
        print("  no ceremony to start from, so it can infer nothing here. This is the")
        print("  ontology's coverage boundary, and it is worth stating in the paper.")

    # ---- vocabulary that would have to be minted -------------------------
    print("\n" + "=" * 74)
    print("4. NEW VOCABULARY THESE RECORDS WOULD REQUIRE")
    print("=" * 74)
    places = Counter()
    for i in items:
        for p in (i.get("dctermsSpatial") or []) + (i.get("country") or []):
            if p:
                places[str(p)] += 1
    concepts = Counter()
    for i in items:
        for c in flat(i.get("edmConceptLabel")) + flat(i.get("dcSubject")):
            concepts[str(c)] += 1
    print("  places not in ycdo:Region (top 12):")
    for p, k in places.most_common(12):
        print("     %-34s %d" % (p[:34], k))
    print("\n  EDM concepts with no YCDO class (top 12):")
    for c, k in concepts.most_common(12):
        print("     %-34s %d" % (c[:34], k))
    print("\n  ycdo:Region would need ~%d new individuals; ycdo:DrumPattern does not"
          % len(places))
    print("  fit an IMAGE of a drum at all -- that needs a PhysicalInstrument class")
    print("  (CIDOC CRM E22 Human-Made Object), which YCDO does not define.")

    # ---- emit Turtle ------------------------------------------------------
    if args.out:
        lines = ["@prefix ycdo: <https://ycdo.org/ontology/> .",
                 "@prefix eu:   <https://ycdo.org/id/europeana/> .",
                 "@prefix dct:  <http://purl.org/dc/terms/> .",
                 "@prefix edm:  <http://www.europeana.eu/schemas/edm/> .",
                 "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .", "",
                 "# Mappable subset of a Europeana query, emitted for coverage testing.",
                 "# Typed ycdo:ExternalHeritageItem, NOT ycdo:DrumPattern: these records",
                 "# lack ceremony, instrument and rhythm, so calling them DrumPatterns",
                 "# would silently corrupt every facet count and evaluation figure.", ""]
        for i in items:
            uri = "eu:" + slug(i.get("id", ""))[:80]
            lines.append("%s a ycdo:ExternalHeritageItem ;" % uri)
            body = ['    dct:title "%s"' % esc(first(i.get("title")))[:300],
                    '    dct:identifier "%s"' % esc(i.get("id", ""))]
            if first(i.get("dataProvider")):
                body.append('    dct:source "%s"' % esc(first(i.get("dataProvider"))))
            if first(i.get("edmIsShownAt")):
                body.append('    ycdo:recordingUri "%s"' % esc(first(i.get("edmIsShownAt"))))
            if first(i.get("type")):
                body.append('    edm:type "%s"' % esc(first(i.get("type"))))
            if first(i.get("country")):
                body.append('    dct:spatial "%s"' % esc(first(i.get("country"))))
            lines.append(" ;\n".join(body) + " .")
            lines.append("")
        path = args.out if os.path.isabs(args.out) else os.path.join(BASE, args.out)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        print("\n  wrote %s (%d items)" % (path, n))


if __name__ == "__main__":
    main()
