# YCDO Evaluation Protocol v2

**Purpose.** Replace an evaluation that cannot fail with one that can. The
protocol answers the question put at ECAT'26: *why does everything score 1.000?*

**Status.** Ablation and agreement tooling implemented and runnable
(`tools/ablation.py`, `tools/make_annotation_sheets.py`, `tools/agreement.py`).
The annotator study needs three human scholars and has not been run.

---

## 1. Why the current numbers are 1.000

Two independent causes. Neither is corpus size.

**1.1 The gold standard is the system's own output.** `ontology/gold-standard.json`
lists, per competency question, the records the reasoned graph returns. Scoring a
deterministic SPARQL query against the answer set of that same query yields
precision = recall = 1.000 by construction. Confirmed: rebuilding the gold
standard as `run(reasoned_graph, cq_query)` reproduces the published Table 5 and
Table 6 exactly, figure for figure.

**1.2 The corpus contains no ambiguity.** `ceremony → deity` is a strict 1:1
function over `data/corpus.ttl`:

| statistic | value |
| --- | --- |
| ceremonies mapping to more than one deity | 0 of 6 |
| records carrying more than one deity | 0 of 31 |
| deities reachable via more than one ceremony | 0 |
| mean candidate-set size per record | **0.955** |

A mean candidate-set size of ~1 means at most one deity is ever consistent with a
record's evidence. Precision 1.000 is therefore guaranteed *before any data is
seen*. **A larger corpus with the same structure will still score 1.000.**

> Retrieval over a knowledge graph is exact: no ranking, no noise, no near
> misses. Precision and recall are the wrong instruments unless the gold standard
> is external and the task admits genuine ambiguity.

---

## 2. Ablation study (`tools/ablation.py`)

Five diagnostics, three of which can fail. Run:

```bash
python tools/ablation.py --json results/ablation.json
```

| | Diagnostic | What it establishes | Current result |
| --- | --- | --- | --- |
| A | Ambiguity audit | Whether there is anything to get wrong | 0/6 ambiguous |
| B | Leave-one-record-out | Recover one hidden deity from its ceremony | P/R/F1 = 1.000 |
| C | **Leave-one-ceremony-out** | Whether the chain *generalises* or *memorises* | **recall 0.000** |
| D | **Discriminability** | Mean number of consistent deities per record | **0.955** |
| E | Ambiguity sweep | Precision as ceremonies gain competing deities | 1.000 → 0.250 |

### 2.1 The finding that matters (C)

Delete one ceremony's `forOrisha` triple and recall for its records collapses to
0.000, because nothing else in the graph implies the deity. Every association
traces to a single hand-authored triple.

**The property chain propagates a curator's mapping; it does not discover
associations.** That is still archivally valuable — it repairs records missing a
redundant tag, which is exactly the retrieval gap the paper documents — but it
must not be reported as knowledge discovery. Say so explicitly and the 1.000
stops looking like overfitting and starts looking like a correctness proof.

### 2.2 The curve to show (E)

| extra deities per ceremony | mean candidates | precision | recall | F1 |
| --- | --- | --- | --- | --- |
| 0 (this corpus) | 1.000 | 1.000 | 1.000 | 1.000 |
| 1 | 2.000 | 0.500 | 1.000 | 0.667 |
| 2 | 3.000 | 0.333 | 1.000 | 0.500 |
| 3 | 4.000 | 0.250 | 1.000 | 0.400 |

This demonstrates the metric *does* respond to ambiguity and locates the corpus
at rate 0. It pre-empts the reviewer's suspicion far better than a defence of the
1.000 itself.

---

## 3. Independent annotator study

### 3.1 Design

- **Annotators:** three Yorùbá music scholars, working independently, blind to
  the system. Two is the minimum; three permits majority consensus.
- **Unit of judgement:** one (competency question × record) cell. 6 × 31 = **186
  judgements per annotator**.
- **Blinding:** for each question the field that gives away the answer is
  replaced with `[withheld]` (e.g. CQ5 hides `orisha` but shows `ceremony`).
  Annotators judge chiefly from `dct:source`, the quoted liner-note citation.
- **Labels:** `1` relevant, `0` not relevant, `?` documentation insufficient.
  The `?` rate is itself a finding about archival description quality.
- **Contested cases:** annotators are asked to flag in `notes` any ceremony that
  could reasonably involve more than one Orisha. These become the ambiguity the
  corpus currently lacks.

```bash
python tools/make_annotation_sheets.py --annotators 3 --out annotation/
# annotators complete annotation/annotatorN.csv following INSTRUCTIONS.md
python tools/agreement.py 'annotation/annotator*.csv' \
       --out ontology/gold-standard-real.json
```

### 3.2 Reporting

Report **Fleiss' κ** overall and per question, plus pairwise **Cohen's κ**.
Interpret on the Landis–Koch scale (>0.80 almost perfect, 0.61–0.80 substantial,
0.41–0.60 moderate).

Two cautions:

- κ is deflated when one label dominates (the *prevalence problem*). Most records
  are irrelevant to any given question, so report raw percentage agreement and
  the positive-class count alongside κ.
- If κ is low, that is a publishable finding about the difficulty of deity
  attribution from liner notes — not a failed experiment. Do not quietly discard
  it.

Score the system against the **consensus** gold standard. Because consensus is
external, precision and recall can now fall below 1.000, and every contested cell
is a place the system is measurably right or wrong.

---

## 4. A baseline worth beating

"Asserted-only SPARQL" is trivially weak: CQ6 scores 0.000 because a field is
absent, not because a search engine failed. Replace it with:

1. **BM25 / Lucene full-text** over the concatenated liner-note prose
   (`dct:source`, `dct:title`, `ycdo:occasion`). This is the honest competitor: a
   keyword engine reading "Festival of Orishanla" and asked for "Obatala".
2. **The live Folkways site search**, queried with each competency question's
   natural-language form, top-10 cut-off. Slow to collect but very persuasive:
   it is what an archivist actually uses today.

Report semantic retrieval against both. Beating BM25 is a real result; beating an
absent field is not.

---

## 5. Ontology coverage boundary (`tools/europeana_probe.py`)

Evidence of generalisation limits, gathered on data YCDO was not built for.
120 Europeana records matching `yoruba AND (drum OR music OR drumming)`:

- **118 of 120 are sound recordings**, chiefly from Europeana Sounds via French
  providers, and many are from **Pobè, Kétou, Sakété, Porto-Novo, Ouidah** — the
  same Benin region as SF 40440.
- **8 of 13 YCDO properties cannot be populated at all**: `family`,
  `leadInstrument`, `performedInCeremony`, `hasOrishaAssociation`,
  `hasRhythmicRatio`, `tempoBpm`, `performedBy`, `validationStatus`.
- With no `performedInCeremony`, the property chain has no premise and infers
  nothing. Free text does mention Ogun (31), Osun (13), Egungun (3), Oya (1), so
  the information is present as prose but not as structure.
- EDM concepts arrive in six languages for one concept; `ycdo:Region` would need
  ~31 new individuals; a photograph of a drum needs a physical-object class
  (CIDOC CRM `E22 Human-Made Object`) that YCDO does not define.

Imported items are typed `ycdo:ExternalHeritageItem`, **not** `ycdo:DrumPattern`,
so facet counts and every evaluation figure are unaffected. Verified: the
combined graph holds 1,449 triples with the DrumPattern count still 31.

State this as the ontology's scope boundary. It is a stronger paper for having
measured where the model stops working.

---

## 6. Europeana ceremony enrichment (`tools/enrich_europeana.py`)

Europeana's `dcDescription` is collection-level boilerplate, repeated verbatim for
every track in a field mission, so it carries no per-record information. The
ceremony and deity **are** named — in the title. Pierre Verger's 1955–57 Dahomey
recordings and Gilbert Rouget's 1952 mission are catalogued in French with explicit
ritual names.

From 232 fetched records: **37 enriched** (75 rows before collapsing duplicate
aggregator copies), 12 deliberately refused, 145 carrying no ritual information.

| Ceremony extracted | Records | Evidence pattern |
| --- | --- | --- |
| Sango-Worship | 16 | *Odun Shango*, *Cérémonie Annuelle de Shango*, first-yam offering |
| Ogun-Festival | 9 | *Cérémonie pour Ogun Edeyi / Igboigbo, Dieu du Fer* |
| Egungun-Masquerade | 6 | *Veillée pour les Revenants*; an *egun* addressing his family |
| Gelede-Ceremony | 2 | *Sortie de masques – gelede* |
| Ifa-Divination | 1 | *itan Odu Ifa* |

Every emitted record carries `ycdo:extractionEvidence` quoting the substring that
fired and `ycdo:validationStatus "machine-extracted"`. Nothing is curator-verified.
Refusals are explicit: *Fatumbi* is Verger's own Yorùbá name, not a deity; *Sàkárà*
is a popular genre, not a ceremony; *réjouissance ou cérémonie* is too vague.

### 6.1 The result: scale without ambiguity

Loading the enriched file more than doubles the population, 31 → **68** patterns,
6 → 10 deities. And `ceremony → deity` **remains a strict 1:1 function**:

| statistic | 31 records | 68 records (enriched) |
| --- | --- | --- |
| ceremonies mapping to >1 deity | 0 of 6 | **0 of 7** |
| mean candidate-set size | 0.955 | **0.982** |
| generalisation recall (C) | 0.000 | **0.000** |
| records carrying >1 deity | 0 | 1 |

**This is a finding, not a failure.** Two unrelated archives — Bascom's and
Lacerda's English liner notes, and Verger's and Rouget's French cataloguing, 36
years and two countries apart — independently exhibit the same one-to-one
structure. Yorùbá ceremony-to-deity attribution genuinely *is* close to a function.

Two consequences, and they pull in opposite directions:

1. **The property chain is musicologically sound.** Its premise holds across
   independent sources. That is a positive result for the ontology's design and
   belongs in the Discussion.
2. **The evaluation still must not be framed as information retrieval.** Volume
   does not manufacture ambiguity. The honest metrics remain the ablation's C and
   D, plus scores against an external gold standard.

### 6.2 A claim the paper makes that this corroborates

Table 4 asserts `Gelede-Ceremony → Iyanla`. Nothing in the committed artifact
supports it (`ycdo:Iyanla` is undeclared and the `forOrisha` link is absent). The
Europeana records supply **independent external evidence**: *Sortie de masques –
gelede* alongside a museum record labelling an *igbin (iya nla)* drum. Worth citing.

### 6.3 Vocabulary and isolation

Three deities the ontology does not declare — `Agbadji`, `Iyanla`, `Shapana` — are
emitted into the output file so it loads standalone. Records are typed
`ycdo:DrumPattern, ycdo:ExternalHeritageItem`, which means loading the file
**changes the population from 31 to 68 and moves every published figure**. Verified
that nothing loads it by default: `tools/evaluate.py` reads only `data/corpus.ttl`,
and the server reads `data/corpus.json`. Include it only via
`python tools/ablation.py --extra data/europeana-enriched.ttl`, and say so in any
table whose numbers it touches.

---

## 7. What to put in the revision

1. Replace Table 5/6 with scores against the **consensus** gold standard, plus κ.
2. Add the ablation table (§2), leading with **C** and **D**.
3. Add the ambiguity sweep curve (§2.2).
4. Reframe the contribution: *reasoning repairs incomplete archival description*,
   not *reasoning discovers cultural associations*.
5. Add the coverage boundary (§5) to Limitations.
6. Report corpus ambiguity statistics next to every 1.000, so the reader can see
   the score is a correctness proof over a deterministic mapping.
7. Add the cross-archive 1:1 result (SS6.1) to the Discussion: two independent
   archives, 36 years and two countries apart, exhibit the same ceremony-to-deity
   function. This validates the property chain's premise.
8. Cite the Europeana corroboration of Gelede -> Iyanla (SS6.2).

## 8. Threats to validity to state plainly

- **Corpus size (n=31)** bounds every estimate; report confidence intervals or
  decline to generalise.
- **Single annotation source per collection**: both corpora's cultural metadata
  derives from one recordist each (Bascom 1951, Lacerda 1987).
- **Circularity risk** persists if the same person authors the ontology and
  judges relevance. Annotators must not be the ontology's authors.
- **One-deity-per-ceremony** is a modelling simplification. Gelede honours Ìyá
  Nlá but its repertoire addresses other spirits; a strict chain over-generates.

---

## 9. Reasoner choice (recorded so it is not relitigated)

Use **Pellet**. Verified 2026-09-01: Pellet 2.2.0 in Protégé 5.6.9 processes
`ontology/ycdo-with-corpus.ttl` in 224 ms and materialises both
`FE4441-01 hasOrishaAssociation Obatala` (property chain) and
`usesInstrument` (sub-property), shown highlighted in the Individuals view.

Do **not** use ELK or jcel. Both are OWL 2 EL reasoners, and YCDO declares five
`owl:inverseOf` axioms — outside the EL profile — which they drop silently. The
paper claims three inference groups (chain, inverse, sub-property); an EL reasoner
supports only two. ELK also does not implement `getObjectPropertyValues`, so
Protégé cannot display the inferred assertion that Figure 2 depends on.

HermiT is no longer an option: Protégé 5.6.x bundles ELK instead, and the Arch
Linux package ships no `plugins/` directory at all (install reasoners via
File > Check for plugins; they land in `~/.Protege/plugins` and appear after a
restart). Every HermiT reference has been changed to Pellet.

`ontology/ycdo-with-corpus.ttl` exists only so Protégé can show the chain firing
on a real record — the ontology alone has no data to reason over. Nothing loads
it; regenerate it rather than editing it.
