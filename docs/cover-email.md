# Cover email — ECAT-2026-0036 revised submission

Fill in the bracketed names, attach the two files listed at the end, and send.
Body is ~320 words: short enough to be read on a phone, long enough to correct
the one misunderstanding that drove most of the questions at the presentation.

---

**Subject:** ECAT-2026-0036 — revised paper and evaluation, with a note on the retrieval scores

---

Dear [Supervisor / Prof. …],

Thank you for the questions after my presentation. They were fair, and working
through them has materially improved the paper. I am attaching a revised version.

One clarification first, because I think it explains most of the discussion. **This
is not a machine learning system.** There is no training set, no test split, and no
model being fitted. The system is a knowledge representation project: I built an
OWL 2 ontology of Yorùbá drumming concepts — deities, ceremonies, ensembles,
rhythmic classes, lineages — over 31 documented recordings from two published
Folkways field collections, and retrieval happens by logical inference and a SPARQL
query rather than by prediction.

That is why precision reads 1.000. A SPARQL query over a reasoned graph is exact,
in the same way a database query is exact: it cannot return a record that fails the
query, nor miss one that satisfies it. A score of 0.8 would indicate a defect, not
realism.

What the panel identified correctly is that precision and recall were the wrong
instruments to report on their own, because they cannot fail here and so demonstrate
nothing. The revision fixes that. I have added an ablation study whose diagnostics
*can* fail, and two of them do: holding out a single ceremony axiom drops recall to
0.000, which shows the inference propagates a curator's mapping rather than
discovering it. That is a more precise and more honest statement of the
contribution — the system repairs archival records whose documentation names a
ceremony but omits the deity it implies, making them findable for the first time.

I have also specified a blind three-annotator study to replace the current gold
standard, and tested the ontology against 120 unrelated Europeana records to
establish where it stops working. Both are described in the revised Sections 3.8,
4.3 and 6.

I would welcome your view on whether the reframing addresses the concern.

With thanks,
[Your name]

---

**Attachments**

1. `FUTA Conference Paper - Yoruba Drum Semantic Retrieval (v2 revised evaluation).docx`
2. `docs/EVALUATION-PROTOCOL.md` — the full ablation and annotator protocol

**If asked what changed in the figures:** Figure 2 is new (Protégé with the Pellet
reasoner running, showing the deity inferred for FE4441-01 rather than stated);
Figure 5 was recaptured from the running system on the 31-record corpus. Both
previously showed the retired demonstration corpus.

---

## If you want a two-line version for a covering note

> Attached is the revised ECAT-2026-0036. The main change addresses the question
> about the perfect retrieval scores: this is an ontology-and-reasoning system
> rather than a machine learning one, so exact scores are expected — but I have
> added an ablation study with diagnostics that can and do fail, which states the
> contribution far more precisely.
