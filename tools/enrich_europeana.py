#!/usr/bin/env python3
"""Enrich Europeana Yoruba records with ceremony and deity tags from their
French and Yoruba titles.

Europeana's `dcDescription` is collection-level boilerplate -- the same sentence
repeated for every track in a field mission -- so it carries no per-record
information. The ceremony and deity ARE named, but in the title:

    "Cérémonie Annuelle De Shango (1)  Odun Shango"   -> Sango-Worship / Sango
    "Ceremonie Pour Ogun Edeyi, Dieu Du Fer"          -> Ogun-Festival / Ogun
    "Veillee Pour Les Revenants /2me Bob."            -> Egungun-Masquerade
    "Sortie De Masques -gelede_"                      -> Gelede-Ceremony / Iyanla
    "Histoire Des Signe D'ifa, 'itan Odu Ifa'"        -> Ifa-Divination / Orunmila

Every rule below is explicit, and every emitted record carries
`ycdo:extractionEvidence` quoting the substring that fired, plus
`ycdo:validationStatus "machine-extracted"`, so a curator can audit or reject
each one. Records whose titles are too vague to classify are deliberately left
untagged rather than guessed at.

Output is written to a SEPARATE file so the paper's 31-record figures are
unaffected unless you explicitly load it.

Run:
    python tools/enrich_europeana.py --rows 232 --out data/europeana-enriched.ttl
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.parse
import urllib.request
import unicodedata
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.europeana.eu/record/v2/search.json"

# ---------------------------------------------------------------------------
# Extraction rules. Order matters: the first matching rule wins for ceremony.
# (regex, ceremony or None, [deities], human-readable justification)
# ---------------------------------------------------------------------------
RULES = [
    (r"odun shango|c[eé]r[eé]monie annuelle de shango",
     "Sango-Worship", ["Sango"], "Odun Sango, the annual Sango ceremony"),
    (r"(offrande|offering).{0,30}ignames?\s+a\s+shango",
     "Sango-Worship", ["Sango"], "first-yam offering to Sango"),
    (r"(chants?|oriki|salutations?|pri[eè]re)\s+(a|à|de|at)\s+shango",
     "Sango-Worship", ["Sango"], "sung or spoken address to Sango"),
    (r"c[eé]r[eé]monie pour ogun|ogun edeyi|ogun igboigbo",
     "Ogun-Festival", ["Ogun"], "ceremony for Ogun, god of iron"),
    (r"sortie de masques.{0,12}gelede|\bgelede\b",
     "Gelede-Ceremony", ["Iyanla"], "Gelede masquerade; Gelede honours Iya Nla"),
    (r"veill[eé]e pour les revenants",
     "Egungun-Masquerade", ["Egungun"],
     "vigil for the returning dead -- the Egungun ancestral masquerade"),
    (r"\begun\b(?!gun)",
     "Egungun-Masquerade", ["Egungun"], "an egun (masked ancestor) speaking"),
    (r"itan odu ifa|signe d'ifa|\bodu ifa\b",
     "Ifa-Divination", ["Orunmila"], "Ifa odu recitation"),
    # deity named with no ceremony recoverable from the title
    (r"agbadji",
     None, ["Agbadji", "Shapana"],
     "dance of the adepts of TWO divinities, Agbadji and Shapana"),
    (r"shapanan?|sakpata",
     None, ["Shapana"], "Shapana (Sakpata), deity of smallpox and the earth"),
    (r"\besu gba-gbe\b",
     None, ["Eshu"], "Yoruba song naming Esu"),
    (r"igbin \(iya ?nla\)",
     None, ["Iyanla"], "igbin drum identified with Iya Nla"),
]

# Substrings that must NEVER be read as a deity or ceremony.
BLOCK = [
    (r"fatumbi", "Pierre Fatumbi Verger's own Yoruba name, not a deity"),
    (r"\bsakara\b", "Sakara is a popular music genre, not a ceremony"),
    (r"r[eé]jouissance ou c[eé]r[eé]monie", "'rejoicing or ceremony' is too vague to classify"),
    (r"pour danser|music for dans", "generic dance music"),
]

# A ceremony greeting the orisha collectively -- evidence that a deity-specific
# ceremony also addresses others. Recorded as a flag, never as an invented tag.
PLURAL = r"salutations? aux orisha|appeler les orisha|greetings to the orisha"

REGION_IRI = {
    "ketou": "Ketou", "kétou": "Ketou", "porto-novo": "Porto-Novo",
    "sakete": "Sakete", "sakété": "Sakete", "pobe": "Pobe", "pobè": "Pobe",
    "adjarra": "Adjarra", "atchoukpa": "Atchoukpa", "ouidah": "Ouidah",
    "adja ouere": "Adja-Ouere", "benin": "Benin", "bénin": "Benin",
}


def flat(v) -> list:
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


def fetch(wskey: str, query: str, rows: int) -> list:
    items, cursor, got = [], "*", 0
    while got < rows:
        url = API + "?" + urllib.parse.urlencode({
            "wskey": wskey, "query": query, "rows": min(100, rows - got),
            "profile": "rich", "cursor": cursor})
        try:
            with urllib.request.urlopen(url, timeout=45) as r:
                d = json.load(r)
        except Exception as e:                                  # noqa: BLE001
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


def esc(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()


slug = lambda s: re.sub(r"[^A-Za-z0-9]+", "-", str(s)).strip("-")


def fold(s: str) -> str:
    """Europeana strips accents inconsistently ('divinits', 'Ceremonie'), so all
    rule matching happens on an accent-folded, whitespace-normalised string."""
    n = unicodedata.normalize("NFKD", str(s))
    return " ".join("".join(c for c in n if not unicodedata.combining(c)).split()).lower()


def classify(title: str) -> dict:
    """Return {ceremony, deities, evidence, rule, blocked, plural}."""
    t = fold(title)
    for pat, why in BLOCK:
        if re.search(fold(pat), t) and not re.search(
                r"odun shango|ceremonie pour ogun|gelede|revenants|odu ifa|agbadji", t):
            return {"blocked": why}
    for pat, cer, deities, why in RULES:
        m = re.search(fold(pat), t)
        if m:
            return {"ceremony": cer, "deities": deities, "rule": why,
                    "evidence": title[max(0, m.start() - 12):m.end() + 12].strip(),
                    "plural": bool(re.search(fold(PLURAL), t))}
    return {}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wskey", default=os.environ.get("EUROPEANA_KEY", "api2demo"))
    ap.add_argument("--query", default="yoruba AND (drum OR music OR drumming)")
    ap.add_argument("--rows", type=int, default=232)
    ap.add_argument("--out", default="data/europeana-enriched.ttl")
    ap.add_argument("--as-pattern", action="store_true",
                    help="type enriched records ycdo:DrumPattern so they enter the "
                         "ablation population (default: ExternalHeritageItem only)")
    args = ap.parse_args()

    print("EUROPEANA CEREMONY / DEITY ENRICHMENT")
    print("query: %s\n" % args.query)
    items = fetch(args.wskey, args.query, args.rows)
    if not items:
        raise SystemExit("no records fetched")
    print("fetched %d records\n" % len(items))

    tagged, blocked, untagged = [], [], []
    for i in items:
        title = " ".join(dict.fromkeys(flat(i.get("title"))))    # dedupe repeats
        res = classify(title)
        if res.get("blocked"):
            blocked.append((title, res["blocked"]))
        elif res.get("deities"):
            spatial = " ".join(flat(i.get("dctermsSpatial")) + flat(i.get("country"))).lower()
            region = next((v for k, v in REGION_IRI.items() if k in spatial), None)
            tagged.append({
                "id": i.get("id", ""), "title": title,
                "ceremony": res.get("ceremony"), "deities": res["deities"],
                "evidence": res["evidence"], "rule": res["rule"],
                "plural": res.get("plural", False), "region": region,
                "provider": (flat(i.get("dataProvider")) or [""])[0],
                "url": (flat(i.get("edmIsShownAt")) or [""])[0],
                "type": (flat(i.get("type")) or [""])[0],
            })
        else:
            untagged.append(title)

    # Europeana holds several aggregator copies of the same recording; collapse
    # them on (folded title, ceremony) so counts describe recordings, not rows.
    uniq, dupes = [], 0
    _seen = set()
    for t in tagged:
        k = (fold(t["title"]), t["ceremony"])
        if k in _seen:
            dupes += 1
            continue
        _seen.add(k)
        uniq.append(t)
    raw_n = len(tagged)
    tagged = uniq

    # ---- report ----------------------------------------------------------
    print("=" * 76)
    print("1. EXTRACTION YIELD")
    print("=" * 76)
    print("  tagged .......... %3d  (%d rows before de-duplicating aggregator copies)"
          % (len(tagged), raw_n))
    print("  duplicates ...... %3d  collapsed" % dupes)
    print("  blocked ......... %3d  (rules that deliberately refuse to guess)" % len(blocked))
    print("  untagged ........ %3d  (title carries no ceremony or deity)" % len(untagged))

    print("\n  ceremonies extracted:")
    for c, n in Counter(t["ceremony"] or "(none)" for t in tagged).most_common():
        print("     %-24s %d" % (c, n))
    print("\n  deities extracted:")
    for d, n in Counter(d for t in tagged for d in t["deities"]).most_common():
        print("     %-24s %d" % (d, n))

    print("\n" + "=" * 76)
    print("2. EVERY TAG, WITH THE EVIDENCE THAT PRODUCED IT")
    print("=" * 76)
    for t in tagged:
        print("  %-22s %-11s  %s" % (t["ceremony"] or "-", ",".join(t["deities"]),
                                     t["title"][:52]))
        print("      why: %s" % t["rule"])
    if blocked:
        print("\n  refused (and why):")
        for title, why in blocked[:6]:
            print("     %-44s %s" % (title[:44], why))

    # ---- did enrichment create ambiguity? --------------------------------
    print("\n" + "=" * 76)
    print("3. DID THIS CREATE THE AMBIGUITY THE EVALUATION NEEDS?")
    print("=" * 76)
    cer_to_or = defaultdict(set)
    for t in tagged:
        if t["ceremony"]:
            cer_to_or[t["ceremony"]].update(t["deities"])
    multi_rec = [t for t in tagged if len(t["deities"]) > 1]
    amb_cer = {c: v for c, v in cer_to_or.items() if len(v) > 1}
    plural = [t for t in tagged if t["plural"]]
    print("  ceremonies mapping to >1 deity ... %d %s"
          % (len(amb_cer), dict((k, sorted(v)) for k, v in amb_cer.items()) or ""))
    print("  records carrying >1 deity ........ %d %s"
          % (len(multi_rec), [t["title"][:40] for t in multi_rec]))
    print("  records greeting the orisha ...... %d  (deity-specific rite also"
          % len(plural))
    print("     addressing others -- the over-generation case, as evidence)")
    print("\n  new deities not declared in ontology/ycdo.ttl:")
    known = open(os.path.join(BASE, "ontology", "ycdo.ttl"), encoding="utf-8").read()
    declared_deities = [d for d in {d for t in tagged for d in t["deities"]}
                        if "ycdo:%s " % d in known]
    declared_cers = [c for c in {t["ceremony"] for t in tagged if t["ceremony"]}
                     if "ycdo:%s " % c in known]
    for d in sorted({d for t in tagged for d in t["deities"]}):
        if d not in declared_deities:
            print("     ycdo:%-14s <- emitted into the output file" % d)

    # ---- emit ------------------------------------------------------------
    types = ("ycdo:DrumPattern, ycdo:ExternalHeritageItem" if args.as_pattern
             else "ycdo:ExternalHeritageItem")
    out = [
        "@prefix ycdo: <https://ycdo.org/ontology/> .",
        "@prefix eu:   <https://ycdo.org/id/europeana/> .",
        "@prefix dct:  <http://purl.org/dc/terms/> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .", "",
        "# Ceremony and deity tags extracted from Europeana titles by",
        "# tools/enrich_europeana.py. EVERY tag is machine-extracted, carries the",
        "# substring that produced it in ycdo:extractionEvidence, and is marked",
        "# ycdo:validationStatus \"machine-extracted\". None of it is curator-",
        "# verified. Load this file ONLY alongside an explicit statement that the",
        "# figures include machine-extracted metadata.", "",
    ]
    # Vocabulary these records require but ontology/ycdo.ttl does not declare.
    # Emitted here so the file is self-contained and loadable on its own.
    need_d = sorted({d for t in tagged for d in t["deities"]} - set(declared_deities))
    need_c = sorted({t["ceremony"] for t in tagged if t["ceremony"]} - set(declared_cers))
    if need_d or need_c:
        out.append("# --- vocabulary missing from ontology/ycdo.ttl ---")
        for d in need_d:
            out.append('ycdo:%s a ycdo:Orisha ; rdfs:label "%s" .' % (d, d))
        for c in need_c:
            out.append('ycdo:%s a ycdo:Ceremony ; rdfs:label "%s" .'
                       % (c, c.replace("-", " ")))
        out.append("")
    for t in tagged:
        uri = "eu:" + slug(t["id"])[:80]
        body = ['    dct:title "%s"' % esc(t["title"])[:300],
                '    dct:identifier "%s"' % esc(t["id"]),
                '    ycdo:validationStatus "machine-extracted"',
                '    ycdo:extractionEvidence "%s"' % esc(t["evidence"])[:200]]
        if t["ceremony"]:
            body.append("    ycdo:performedInCeremony ycdo:%s" % t["ceremony"])
        for d in t["deities"]:
            body.append("    ycdo:hasOrishaAssociation ycdo:%s" % d)
        if t["provider"]:
            body.append('    dct:source "%s"' % esc(t["provider"]))
        rid = "eu:rec-" + slug(t["id"])[:76]
        body.append("    ycdo:hasRecording %s" % rid)
        out.append("%s a %s ;" % (uri, types))
        out.append(" ;\n".join(body) + " .")
        out.append("")
        rec = ["    ycdo:recordingUri \"%s\"" % esc(t["url"])] if t["url"] else []
        if t["region"]:
            rec.append("    ycdo:recordedInRegion ycdo:%s" % t["region"])
        if rec:
            out.append("%s a ycdo:Recording ;" % rid)
            out.append(" ;\n".join(rec) + " .")
            out.append("")

    path = args.out if os.path.isabs(args.out) else os.path.join(BASE, args.out)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("\n  wrote %s (%d enriched records, typed %s)" % (path, len(tagged), types))


if __name__ == "__main__":
    main()
