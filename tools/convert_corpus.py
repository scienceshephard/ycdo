#!/usr/bin/env python3
"""Convert the YCDO corpus (corpus.json) into RDF Turtle.

The corpus holds real archival records, so any field the source documentation
does not provide is null and simply produces no triple. Provenance (collection,
catalogue number, track, recordist) is emitted as dct:source on the recording.

Run:

    python tools/convert_corpus.py data/corpus.json data/corpus.ttl
"""
import json
import re
import sys

YCDO = "https://ycdo.org/ontology/"
ID = "https://ycdo.org/id/"
DCT = "http://purl.org/dc/terms/"

REGION_IRI = {
    "Oyo": "Oyo", "Ondo": "Ondo", "Osun": "Osun-Region",
    "Ogun": "Ogun-Region", "Lagos": "Lagos", "Ekiti": "Ekiti",
    "Pobe": "Pobe", "Sakete": "Sakete", "Ketou": "Ketou",
    "Adjarra": "Adjarra", "Atchoukpa": "Atchoukpa",
}


def slug(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def ratio_iri(r: str) -> str:
    # numeric YDNL ratios ("3:4") and analytical divisions ("binary"/"ternary")
    if ":" in r:
        return "Ratio-" + r.replace(":", "-")
    return "Ratio-" + r.capitalize()


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def convert(corpus: dict) -> str:
    sources = {s["key"]: s for s in corpus.get("sources", [])}
    out = [
        "@prefix ycdo: <%s> ." % YCDO,
        "@prefix id:   <%s> ." % ID,
        "@prefix dct:  <%s> ." % DCT,
        "@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for p in corpus["patterns"]:
        pid = "id:" + p["pattern_id"]
        a = p["cultural_annotation"]
        lines = [
            '    dct:title "%s"' % esc(p["title"]),
            '    dct:identifier "%s"' % esc(p["pattern_id"]),
        ]
        if p.get("family"):
            lines.append("    ycdo:family ycdo:%s" % p["family"])
        if p.get("tempo_bpm") is not None:
            lines.append('    ycdo:tempoBpm "%d"^^xsd:integer' % p["tempo_bpm"])
        if p.get("metric_ratio"):
            lines.append("    ycdo:hasRhythmicRatio ycdo:%s" % ratio_iri(p["metric_ratio"]))
        if a.get("lead_instrument"):
            lines.append("    ycdo:leadInstrument ycdo:%s" % a["lead_instrument"])
        if a.get("ceremony"):
            lines.append("    ycdo:performedInCeremony ycdo:%s" % a["ceremony"])
        if a.get("occasion"):
            lines.append('    ycdo:occasion "%s"' % esc(a["occasion"]))
        if a.get("validation_status"):
            lines.append('    ycdo:validationStatus "%s"' % esc(a["validation_status"]))
        rid = "id:rec-" + p["pattern_id"]
        lines.append("    ycdo:hasRecording %s" % rid)
        if a.get("source_drummer_id"):
            did = "id:drummer-" + slug(a["source_drummer_id"])
            lines.append("    ycdo:performedBy %s" % did)
        # only the direct Orisha tag where present (ceremony-only patterns omit it)
        if a.get("orisha_id"):
            lines.append("    ycdo:hasOrishaAssociation ycdo:%s" % a["orisha_id"])
        out.append("%s a ycdo:DrumPattern ;" % pid)
        out.append(" ;\n".join(lines) + " .")
        out.append("")
        # recording with provenance
        rec_lines = []
        if a.get("regional_variant"):
            region = REGION_IRI.get(a["regional_variant"], slug(a["regional_variant"]))
            rec_lines.append("    ycdo:recordedInRegion ycdo:%s" % region)
        if a.get("recording_uri"):
            rec_lines.append('    ycdo:recordingUri "%s"' % esc(a["recording_uri"]))
        src = p.get("source")
        if src:
            meta = sources.get(src.get("key"), {})
            citation = ", ".join(x for x in [
                meta.get("collection"), meta.get("catalog"), src.get("track"),
                ("recorded by %s, %s" % (meta["recordist"], meta["recorded"])) if meta.get("recordist") else None,
            ] if x)
            if citation:
                rec_lines.append('    dct:source "%s"' % esc(citation))
            if meta.get("published"):
                rec_lines.append('    dct:date "%d"^^xsd:gYear' % meta["published"])
        out.append("%s a ycdo:Recording ;" % rid)
        out.append(" ;\n".join(rec_lines) + " .")
        out.append("")
        # drummer + lineage, only where the source credits them
        if a.get("source_drummer_id"):
            did = "id:drummer-" + slug(a["source_drummer_id"])
            out.append("%s a ycdo:Drummer ;" % did)
            dl = ['    rdfs:label "%s"' % esc(a["source_drummer_id"])]
            if a.get("lineage"):
                dl.append("    ycdo:belongsToLineage ycdo:%s" % a["lineage"])
            out.append(" ;\n".join(dl) + " .")
            out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "data/corpus.json"
    dst = sys.argv[2] if len(sys.argv) > 2 else "data/corpus.ttl"
    with open(src, encoding="utf-8") as f:
        corpus = json.load(f)
    with open(dst, "w", encoding="utf-8") as f:
        f.write(convert(corpus))
    print("Wrote %s (%d patterns)" % (dst, len(corpus["patterns"])))
