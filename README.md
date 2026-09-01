# YCDO — Semantic Metadata Retrieval System for Yorùbá Cultural Drum Archives

A working implementation of the system described in the paper *A Semantic
Metadata Retrieval System for Yorùbá Cultural Drum Archives*. It turns a corpus
of Yorùbá drum patterns into an RDF knowledge graph governed by an OWL ontology
(the **Yorùbá Cultural Drum Ontology, YCDO**), and serves faceted semantic
search, a live SPARQL endpoint, ontology based query expansion, and a precision
and recall evaluation harness, behind a polished web interface.

This is the retrieval layer. It is designed to sit on top of the YDNL encoding
work: YDNL encodes the patterns, YCDO describes, links, and retrieves them.

## What maps to what in the paper

| Paper concept | In this codebase |
| --- | --- |
| Ontology engineering (YCDO) | `ontology/ycdo.ttl` (Turtle TBox + vocabulary) |
| Metadata schema, Dublin Core + CIDOC CRM alignment | `src/graph.js` (corpus to triples) |
| RDF knowledge graph in a triplestore | `src/store.js` (in memory triple store) |
| Reasoner (inferred relationships) | `src/reasoner.js` (inverse, sub property, ceremony to Orisha) |
| SPARQL endpoint | `src/sparql.js` + `POST /api/sparql` |
| Semantic query expansion + faceted search | `src/search.js` + `POST /api/search` |
| Precision / recall / F1 / MAP + CQ coverage | `src/metrics.js` + `GET /api/evaluation` |
| Competency questions, gold standard | `ontology/gold-standard.json` |
| Faceted UI, pattern detail, instance graph | `web/` (React) |

## Layout

```
ontology/   ycdo.ttl, gold-standard.json, generators
data/       corpus.json (20 demonstration patterns) + generator
src/        framework independent semantic core (no web dependency)
server/     Express REST + SPARQL service, serves the built web app
web/        React + Vite single page interface
```

The `src/` core has no dependency on Express or React, so the same engine can be
reused in a command line tool, another service, or tests.

## Running it

Requires Node 18+.

```bash
# 1. install server deps and build the web app, then start everything
npm install
npm start            # builds web, serves API + UI on http://localhost:4000
```

For development with hot reload, use two terminals:

```bash
npm run server       # API on :4000
npm run web:dev      # Vite dev server on :5173, proxies /api to :4000
```

### The Python tools

`tools/` needs `rdflib`, `owlrl` and `python-docx`, which live in the project venv.
Plain `python tools/evaluate.py` will fail with `ModuleNotFoundError: No module
named 'rdflib'` — activate first, or call the venv interpreter directly:

```bash
source .venv/bin/activate      # then plain `python` works
python tools/evaluate.py       # reproduces the paper's Tables 5 and 6

# or, without activating:
.venv/bin/python tools/evaluate.py
```

If the venv is missing, recreate it with:

```bash
python3 -m venv .venv && .venv/bin/python -m pip install rdflib owlrl python-docx
```

| Script | Purpose |
| --- | --- |
| `tools/evaluate.py` | reproduces the published retrieval evaluation |
| `tools/ablation.py` | the five diagnostics that can fail (see `docs/EVALUATION-PROTOCOL.md`) |
| `tools/make_annotation_sheets.py` | builds blind relevance-judgement sheets |
| `tools/agreement.py` | Fleiss' / Cohen's kappa, emits a consensus gold standard |
| `tools/europeana_probe.py` | measures which YCDO properties external data can populate |
| `tools/enrich_europeana.py` | extracts ceremony and deity tags from Europeana titles |

`tools/convert_corpus.py` is **retired**: it reads a `sources` block that the
committed `data/corpus.json` no longer has, so running it would overwrite the 31
real records in `data/corpus.ttl` with the 20 synthetic ones. Treat
`data/corpus.ttl` as the source of truth.

Regenerate the data or the gold standard if you change the corpus:

```bash
npm run gen:corpus
npm run gen:gold
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/stats` | triple counts, pattern count |
| GET | `/api/facets` | facet dimensions |
| POST | `/api/search` | `{ text, filters, expand }` faceted search |
| GET | `/api/patterns/:code` | pattern detail + instance graph |
| POST | `/api/sparql` | `{ query }` SPARQL SELECT |
| GET | `/api/ontology` | classes and object properties |
| GET | `/api/evaluation` | semantic vs keyword retrieval scores |

## Interface

* **Search** — faceted navigation by Orisha, ceremony, rhythmic ratio, lead
  instrument, family, region, lineage, and validation. The *ontology expansion*
  toggle switches between asserted only and asserted plus inferred retrieval.
  Inferred Orisha tags are marked with a dashed green chip and a `⁺`.
* **Pattern detail** — cultural metadata, an audio placeholder, the RDF triples,
  and a rendered instance graph (the focal pattern and its typed links).
* **SPARQL** — a live console with sample queries.
* **Evaluation** — semantic vs keyword retrieval, scored against the gold
  standard, with a per competency question breakdown.
* **Ontology** — the YCDO classes and object properties with their axioms.

## Notes on scope

The triple store, reasoner, and SPARQL engine are compact, self contained
implementations sufficient for this corpus and for the competency questions in
the paper; a production deployment would swap the in memory store for a full
triplestore (for example Apache Jena or GraphDB) behind the same `src/` API. The
corpus of 20 patterns is demonstration data generated by `data/gen_corpus.mjs`;
some records intentionally omit the direct Orisha tag so that query expansion and
the reasoner have a visible effect in both search and the evaluation harness.
