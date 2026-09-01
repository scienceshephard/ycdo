# Migrating the YCDO engine to Protege + Apache Jena Fuseki

This guide moves the semantic core off the hand built JavaScript engine and onto
the standard stack the comparable projects use: the ontology authored in Protege,
served from Apache Jena Fuseki with live reasoning, queried over SPARQL. The
React frontend stays.

## What changes

Before: a custom Turtle parser, triple store, SPARQL evaluator, and reasoner,
all written by hand in `src/`, wrapped by an Express API.

After: Protege authors and checks the ontology, Fuseki stores the data and
answers SPARQL with inference, and the Express layer becomes a thin proxy that
forwards queries to Fuseki. Everything in the old `src/` folder is retired.

The single most important change is semantic, not mechanical. The ceremony to
Orisha rule that used to live in `src/reasoner.js` is now a real OWL 2 property
chain axiom in the ontology:

    ycdo:hasOrishaAssociation owl:propertyChainAxiom ( ycdo:performedInCeremony ycdo:forOrisha ) .

Any OWL 2 reasoner materialises it. You no longer maintain reasoning code.

## File layout

    ontology/ycdo.ttl                 the OWL 2 ontology (open this in Protege)
    ontology/gold-standard.json       curator relevance judgements (unchanged)
    data/corpus.json                  the demonstration corpus (unchanged)
    data/corpus.ttl                   the corpus as RDF, generated from the json
    fuseki/ycdo.rules                 Jena rules (property chain, inverse, subproperty)
    fuseki/ycdo-config.ttl            Fuseki dataset config with inference enabled
    queries/competency-questions.rq   the six CQ queries as standard SPARQL
    tools/convert_corpus.py           regenerates corpus.ttl from corpus.json
    tools/evaluate.py                 reproduces the evaluation on the standard stack

## Step 1. Open and verify the ontology in Protege

1. Install Protege 5.6 or later from protege.stanford.edu.
2. Open `ontology/ycdo.ttl`. You will see the classes, object properties, the
   property chain on `hasOrishaAssociation`, and the controlled vocabulary.
3. Reasoner menu, start Pellet. NOTE: Protege 5.6.x no longer bundles HermiT (it
   ships ELK), and the Arch Linux package ships no plugins directory at all, so
   install Pellet via File > Check for plugins; it lands in ~/.Protege/plugins and
   appears after a restart. Do NOT use ELK or jcel here: they are OWL 2 EL
   reasoners and YCDO declares 5 owl:inverseOf axioms, which are outside the EL
   profile and would be silently dropped. With reasoning on, open any
   ceremony only pattern once you have loaded data, or simply confirm the
   ontology is consistent and the property chain is recognised under
   inferred axioms. This is the screenshot evidence the reviewers asked for.
4. Protege is now the authoritative editor. Edit here, export as Turtle, commit.

## Step 2. Install Apache Jena Fuseki

1. Install a Java 17+ runtime. You already build SupplyOS, so this is in place.
2. Download Apache Jena Fuseki from jena.apache.org (the "Fuseki" standalone
   server). Unzip it and put `fuseki-server` on your path, or call it directly.

## Step 3. Run the endpoint with reasoning

From the `ycdo-semantic/` directory:

    fuseki-server --config=fuseki/ycdo-config.ttl

The config loads `ontology/ycdo.ttl` and `data/corpus.ttl` into an inference
model backed by `fuseki/ycdo.rules`, so the SPARQL endpoint returns inferred
triples live. The endpoint is at:

    http://localhost:3030/ycdo/sparql

Note on reasoning choice: Fuseki's built in OWL reasoner does not process OWL 2
property chains. That is why the config uses Jena's GenericRuleReasoner with
`fuseki/ycdo.rules`, which states the chain explicitly. The
`owl:propertyChainAxiom` stays in the ontology so Protege and full reasoners
such as Pellet still use it; the rule file is the equivalent for Fuseki. Both
produce the same inferences, verified in Step 5.

## Step 4. Test the competency questions

Open `http://localhost:3030/#/dataset/ycdo/query`, paste a query from
`queries/competency-questions.rq`, and run it. CQ1 and CQ6 return the ceremony
only patterns because the endpoint reasons. Turn the reasoner off (point the
dataset at the plain base model) and those rows disappear: that gap is the
keyword versus semantic result in the paper.

## Step 5. Reproduce the evaluation

`tools/evaluate.py` loads the same ontology and corpus, runs OWL 2 RL reasoning
with owlrl (the rule family Fuseki uses), and scores every competency question
against the gold standard, with and without reasoning.

    pip install rdflib owlrl
    python tools/evaluate.py

Validated output on the synthetic corpus the migration was verified against:

    Property-chain inferences (no direct Orisha tag):
      DP-1001 -> Sango,  DP-1005 -> Obatala,  DP-1009 -> Eshu,
      DP-1013 -> Yemoja, DP-1017 -> Orunmila

    Keyword baseline (asserted only): P=1.000 R=0.944 F1=0.967 MAP=0.944 cov=0.833
    Semantic (OWL 2 reasoning):       P=1.000 R=1.000 F1=1.000 MAP=1.000 cov=1.000

These matched the old JavaScript engine exactly, so the migration is faithful.

NOTE: the corpus has since been replaced with real archival data (Folkways
FE 4441 and SF 40440 — see the README's corpus section), so current runs show
the real-data numbers: keyword R=0.708 cov=0.667, semantic R=1.000 cov=1.000.

## Step 6. Repoint the React frontend (DONE)

This step is implemented. `server/index.js` no longer imports the hand built
core: it queries Fuseki over SPARQL (`server/fuseki.js`) and keeps only the
presentation logic — faceted counting and the evaluation scoring — in
`server/search.js`. The `src/` folder has been deleted. The asserted-only
condition (the keyword baseline and the expansion toggle off) is served by a
second non-reasoning Fuseki service, `/ycdo-base`, added to
`fuseki/ycdo-config.ttl`. Start Fuseki, then the server:

    fuseki/run.sh              # or: fuseki-server --config=fuseki/ycdo-config.ttl
    npm run server

Every API response was verified identical to the old engine (search result
sets, facet counts, inferred Orisha chips, pattern detail triples and instance
graphs, ontology summary, and all evaluation metrics). The original sketch for
reference:

    import express from "express";
    const FUSEKI = "http://localhost:3030/ycdo/sparql";

    async function select(query) {
      const res = await fetch(FUSEKI, {
        method: "POST",
        headers: { "Content-Type": "application/sparql-query",
                   "Accept": "application/sparql-results+json" },
        body: query,
      });
      const data = await res.json();
      return data.results.bindings.map((b) =>
        Object.fromEntries(Object.entries(b).map(([k, v]) => [k, v.value])));
    }

    const PREFIX = "PREFIX ycdo: <https://ycdo.org/ontology/> " +
                   "PREFIX dct: <http://purl.org/dc/terms/> ";

    const app = express();
    app.use(express.json());

    // /api/sparql becomes a straight pass through
    app.post("/api/sparql", async (req, res) =>
      res.json(await select(req.body.query)));

    // /api/search builds SPARQL from the facet selections, then queries Fuseki.
    // Each selected facet adds one triple pattern; the Orisha facet uses
    // ycdo:hasOrishaAssociation, which Fuseki has already expanded by reasoning,
    // so the expand toggle is now just "query the reasoning endpoint".
    app.post("/api/search", async (req, res) => {
      const f = req.body.filters || {};
      const where = ["?p a ycdo:DrumPattern ; dct:identifier ?code ; dct:title ?title ."];
      if (f.orisha)     where.push(`?p ycdo:hasOrishaAssociation ycdo:${f.orisha} .`);
      if (f.ceremony)   where.push(`?p ycdo:performedInCeremony ycdo:${f.ceremony} .`);
      if (f.instrument) where.push(`?p ycdo:leadInstrument ycdo:${f.instrument} .`);
      const q = `${PREFIX} SELECT ?code ?title WHERE { ${where.join(" ")} }`;
      res.json({ results: await select(q) });
    });

    app.listen(4000);

The `src/` folder (store, graph, turtle, reasoner, search, sparql, metrics) is
no longer imported and can be deleted. Fuseki now does all of it.

Alternative: query Fuseki directly from React (client side faceted search, the
Sampo-UI style) by pointing the `fetch` calls in `web/src/api.js` at the Fuseki
endpoint. Either works; the thin proxy above is the smaller change and avoids
CORS configuration.

## What this buys you for the paper

The methodology section can now name real, citable tools: ontology authored in
Protege, OWL 2 with a property chain axiom, served from Apache Jena Fuseki,
reasoning by Jena rules, retrieval over SPARQL, evaluation reproduced by the
script in `tools/`. That is exactly the detail and reproducibility the reviewers
asked for, and it makes the Protege claim already in your manuscript true.
