#!/usr/bin/env python3
"""Build the ECAT'26 camera-ready manuscript (ECAT-2026-0036) as .docx.

Formatting follows the acceptance letter (Times New Roman 12pt, single column,
single line spacing, max 12 pages, MS Word) and the ECAT_2026 template notes
(APA 6th citations, table titles above / figure titles below, References
centered and not bolded, doi:xxxx format).
"""
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

FONT = "Times New Roman"

doc = Document()

# ---- base styles -----------------------------------------------------------
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.line_spacing = 1.0
# east-asian fallback
rpr = normal.element.get_or_add_rPr()
rfonts = rpr.get_or_add_rFonts()
rfonts.set(qn("w:eastAsia"), FONT)

for s in doc.sections:
    s.left_margin = Inches(1.0)
    s.right_margin = Inches(1.0)
    s.top_margin = Inches(1.0)
    s.bottom_margin = Inches(1.0)

MARKUP = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")

def runs(par, text, size=None, base_bold=False, base_italic=False):
    for part in MARKUP.split(text):
        if not part:
            continue
        r = par.add_run()
        bold, italic, mono = base_bold, base_italic, False
        if part.startswith("**") and part.endswith("**"):
            r.text, bold = part[2:-2], True
        elif part.startswith("*") and part.endswith("*"):
            r.text, italic = part[1:-1], True
        elif part.startswith("`") and part.endswith("`"):
            r.text, mono = part[1:-1], True
        else:
            r.text = part
        r.bold, r.italic = bold, italic
        r.font.name = "Courier New" if mono else FONT
        if mono:
            r.font.size = Pt((size or 12) - 1)
        elif size:
            r.font.size = Pt(size)
    return par

def para(text="", align=None, size=None, bold=False, italic=False,
         space_after=6, space_before=0, indent=None, hanging=False):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.0
    if hanging:
        pf.left_indent = Inches(0.5)
        pf.first_line_indent = Inches(-0.5)
    elif indent:
        pf.left_indent = Inches(indent)
    if text:
        runs(p, text, size=size, base_bold=bold, base_italic=italic)
    return p

def h1(text):
    para(text, bold=True, space_before=9, space_after=4)

def h2(text):
    para(text, bold=True, space_before=7, space_after=3)

def body(text):
    p = para(text, space_after=4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p

def listing(lines):
    for i, ln in enumerate(lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0 if i < len(lines) - 1 else 6)
        pf.space_before = Pt(6 if i == 0 else 0)
        pf.left_indent = Inches(0.4)
        pf.line_spacing = 1.0
        r = p.add_run(ln)
        r.font.name = "Courier New"
        r.font.size = Pt(9.5)

def table(label, title, headers, rows, widths=None, font_size=10):
    # label + italic title ABOVE the table (template rule)
    p = para(space_before=8, space_after=4)
    runs(p, label + " ")
    runs(p, title, base_italic=True)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    all_rows = [headers] + rows
    for ri, row in enumerate(all_rows):
        for ci, cell in enumerate(row):
            c = t.rows[ri].cells[ci]
            c.paragraphs[0].text = ""
            pr = c.paragraphs[0]
            pr.paragraph_format.space_after = Pt(1)
            pr.paragraph_format.space_before = Pt(1)
            runs(pr, str(cell), size=font_size, base_bold=(ri == 0))
    if widths:
        for ci, w in enumerate(widths):
            for ri in range(len(all_rows)):
                t.rows[ri].cells[ci].width = Inches(w)
    para(space_after=6)

def figure(path, label, caption, width=6.3):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Inches(width))
    cp = para(space_after=6)
    runs(cp, label + " ", base_italic=True, size=11)
    runs(cp, caption, base_italic=True, size=11)

def placeholder(label, caption, instructions):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    cell.paragraphs[0].text = ""
    pr = cell.paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pr.paragraph_format.space_before = Pt(10)
    pr.paragraph_format.space_after = Pt(10)
    runs(pr, instructions, size=11, base_bold=True)
    cp = para(space_after=6, space_before=2)
    runs(cp, label + " ", base_italic=True, size=11)
    runs(cp, caption, base_italic=True, size=11)

# ============================================================================
# FRONT MATTER
# ============================================================================
para("A Semantic Metadata Retrieval System for Yorùbá Cultural Drum Archives",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, space_after=12)

para("Opeyemi G. Raphael-Ogbe — Department of Computer Science", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
para("Oluwatosin L. Ogbeide — Department of Data Science and Artificial Intelligence", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
para("Olusola O. Ajayi — Department of Software Engineering", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
para("Faculty of Computing, Adekunle Ajasin University, Akungba-Akoko, Ondo State, Nigeria", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("Correspondence: opeogbe22@gmail.com", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

para("**Acknowledgements and Declarations:**", space_after=2)
body("The authors acknowledge the Smithsonian Center for Folklife and Cultural Heritage, whose "
     "published field documentation (Folkways FE 4441 and SF 40440) underlies the evaluation corpus. "
     "Funding: Not applicable. The authors declare no conflicts of interest. The source code, "
     "ontology, corpus, and evaluation scripts are openly available at "
     "https://github.com/scienceshephard/ycdo.git.")

# ---- Abstract --------------------------------------------------------------
para("Abstract", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, space_before=10, space_after=4)
body("Nigerian institutions are digitising their musical heritage, but the resulting archives pair "
     "sound files with flat keyword catalogues that cannot answer the questions researchers, curators, "
     "and culture bearers actually ask. This paper presents a semantic metadata retrieval system for "
     "Yorùbá cultural drum archives built on the Yorùbá Cultural Drum Ontology (YCDO), a Web Ontology "
     "Language (OWL 2) model engineered from competency questions and aligned with Dublin Core and the "
     "CIDOC Conceptual Reference Model. A corpus of 31 documented recordings from two published field "
     "collections (Folkways FE 4441, 1951; Smithsonian Folkways SF 40440, 1987) was converted to a "
     "Resource Description Framework (RDF) knowledge graph served by an Apache Jena Fuseki triplestore "
     "with rule-based reasoning, and queried through the SPARQL query language behind a faceted search "
     "interface. A single OWL 2 property-chain axiom infers a pattern's deity association from its "
     "ceremony, recovering associations for six archival records whose liner notes name a ceremony but "
     "no deity. Evaluated against a curator gold standard over six competency questions, keyword-only "
     "retrieval achieved macro recall 0.708 and question coverage 0.667, while semantic retrieval with "
     "reasoning achieved precision, recall, F-measure, mean average precision, and coverage of 1.000, "
     "exceeding all pre-registered targets. The system is proposed as reusable national infrastructure "
     "for culturally faithful access to African intangible heritage collections.")
kp = para(space_after=10)
runs(kp, "*Keywords:* semantic retrieval, ontology engineering, knowledge graph, SPARQL, cultural heritage, Yorùbá drumming")

# ============================================================================
# 1. INTRODUCTION
# ============================================================================
h1("1. Introduction")
body("Cultural heritage is increasingly a data problem. As Nigerian and African institutions digitise "
     "their sound archives, the volume of recordings grows faster than the means of finding the right "
     "recording. The International Library of African Music alone holds tens of thousands of digitised "
     "recordings (International Library of African Music [ILAM], 2024), and access to such collections "
     "through mainstream, Western-oriented retrieval methods is known to be poor (Cornelis, Lesaffre, "
     "Moelants, & Leman, 2010). These collections are a form of cultural big data, yet most are "
     "catalogued with flat records that capture a title, a performer, and a place — not the cultural "
     "structure that gives a Yorùbá drum pattern its meaning.")
body("Yorùbá drum music is unusually information-rich. The dùndún is a speech surrogate that reproduces "
     "the tone levels of the language (Durojaye, Knowles, Patten, Garcia, & McBeath, 2021), and the "
     "bàtá encodes Orisha worship through stroke timbre and ensemble role (González & Oludare, 2021; "
     "Villepastour, 2010; Euba, 1990). A companion line of work has produced an encoding language for "
     "the patterns themselves (Raphael-Ogbe, Ajayi, & Ayegbusi, 2026). What is missing is the layer "
     "above the file: a way to describe, link, and retrieve archived patterns by the concepts that "
     "matter to the tradition. Keyword search cannot do this, because keywords do not know that the "
     "ìyá ìlù is the lead drum of the ensemble, that a festival of Orishanla implies an association "
     "with the deity Obatala, or that a query for one Orisha should expand to its ceremonies.")
body("Semantic technologies — ontologies, the Resource Description Framework (RDF), and the SPARQL "
     "query language — were created to make such relationships explicit and queryable, and they "
     "underpin the major cultural heritage platforms (Doerr, 2003; Hyvönen, 2023). Music-specific "
     "ontologies exist (Raimond, Abdallah, Sandler, & Giasson, 2007; de Berardinis et al., 2023c), but "
     "by their own authors' description they model Western music metadata and do not represent Yorùbá "
     "concepts. This paper closes that gap for Yorùbá drum archives. Its objectives are: "
     "(1) to develop an interoperable metadata structure for Yorùbá drum archives; "
     "(2) to design semantic search for culturally faithful retrieval; "
     "(3) to enable inference-backed retrieval by deity, ceremony, rhythm, and region; and "
     "(4) to improve the accessibility of digital preservation, treating the result as national "
     "infrastructure for safeguarding intangible cultural heritage (UNESCO, 2003).")
body("The contribution is fourfold: the Yorùbá Cultural Drum Ontology (YCDO), an OWL 2 model engineered "
     "from competency questions; a metadata schema aligned with Dublin Core and the CIDOC Conceptual "
     "Reference Model (CRM); an RDF knowledge graph of 31 documented archival recordings served with "
     "live rule reasoning; and a reproducible evaluation showing that reasoning lifts macro recall from "
     "0.708 to 1.000 against a curator gold standard. Section 2 reviews related work, Section 3 details "
     "the methodology, Section 4 presents the results, Section 5 discusses them against the objectives, "
     "and Section 6 concludes.")

# ============================================================================
# 2. LITERATURE REVIEW
# ============================================================================
h1("2. Literature Review")

h2("2.1 Semantic Infrastructures for Cultural Heritage")
body("The CIDOC CRM is an event-centric ontology developed by the museum community to integrate "
     "heterogeneous collection data, standardised as ISO 21127 (Doerr, 2003), and the Europeana Data "
     "Model unifies metadata from thousands of European institutions as linked open data (Europeana "
     "Foundation, 2017). The most complete demonstration that this approach scales to end users is the "
     "Sampo model and portal series, which serves faceted semantic search directly over SPARQL "
     "endpoints in a dozen national portals (Hyvönen, 2023). A recent bibliometric study of 798 "
     "articles on knowledge-graph-driven preservation of intangible heritage confirms the field is "
     "growing rapidly, but its implementation paradigms remain concentrated in Chinese and Western "
     "institutions (Ren & Lam, 2026). These efforts prove that ontology-driven retrieval works at "
     "national scale; none of them carries a model of African musical concepts.")

h2("2.2 Music Ontologies and Music Knowledge Graphs")
body("Within music, the Music Ontology describes artists, works, performances, and recordings "
     "(Raimond et al., 2007), and DOREMUS publishes detailed catalogues of classical works as a linked "
     "data graph (Achichi, Lisena, Todorov, Troncy, & Delahousse, 2018). The current state of the art "
     "is the Polifonia Ontology Network, a modular semantic backbone for musical heritage built around "
     "metadata, content, provenance, and instrument modules (de Berardinis et al., 2023c), with the "
     "Music Meta module offering a flexible model for music metadata interoperability (de Berardinis, "
     "Carriero, Meroño-Peñuela, Poltronieri, & Presutti, 2023b), demonstrated at scale by the ChoCo "
     "harmony knowledge graph (de Berardinis, Meroño-Peñuela, Poltronieri, & Presutti, 2023a). These "
     "models are mature and reusable, but their authors describe Music Meta as an abstraction for "
     "Western music metadata; none models Orisha association, speech-surrogate rhythm, stroke timbre, "
     "or the ensemble interdependence that defines Yorùbá drumming.")

h2("2.3 Knowledge Graphs for Intangible Cultural Heritage")
body("A vigorous recent literature constructs knowledge graphs for intangible cultural heritage (ICH) "
     "in other traditions. Fan, Wang, and Hodel (2023) built CICHMKG, a multimodal knowledge graph of "
     "Chinese ICH with 1.77 million triples, and Liang, Xie, Tan, and Zhang (2025) demonstrated the "
     "ontology-first method end to end for embroidered Qingyang sachets: a domain ontology is designed, "
     "resources are converted to semantic triples, and the graph supports knowledge discovery that flat "
     "records cannot. Yet African traditions are nearly absent from this literature (Ren & Lam, 2026). "
     "The present work applies the same ontology-first method — with the retrieval-effectiveness "
     "evaluation these ICH studies typically lack — to a West African drumming tradition.")

h2("2.4 Yorùbá Drumming: Musicological and Computational Studies")
body("The musicological foundation is deep: Euba (1990) documents the dùndún tradition, and "
     "Villepastour (2010) decodes the bàtá's coded speech. Recent empirical work has quantified the "
     "speech-surrogacy claim acoustically (Durojaye, Knowles, et al., 2021) and perceptually "
     "(Durojaye, Fink, et al., 2021), and analysed the organology–phonology interface of both drums "
     "(González & Oludare, 2021). On the semantic side, Hassan, Odejobi, Ogunfolakan, and Adejuwon "
     "(2013) engineered an ontology for the Yorùbá cultural heritage domain broadly — regional "
     "precedent, but without a drum-music vocabulary, a populated archive, or a retrieval evaluation. "
     "The companion YorubaDrum Notation Language encodes the internal structure of the patterns "
     "themselves (Raphael-Ogbe et al., 2026); the present system is the retrieval layer above that "
     "encoding.")

h2("2.5 Ontology-Based Query Expansion")
body("Query expansion is the canonical mechanism by which ontologies improve retrieval. A recent "
     "systematic review concludes that ontology-based approaches suit domain-specific search best — "
     "precisely the setting of a specialised archive (Allahim, Cherif, & Imine, 2025) — and hybrid "
     "ontology-based retrieval models continue to report double-digit gains in precision and recall "
     "over keyword baselines (Kumar & Sharma, 2023). The mechanism used here is stronger than "
     "thesaurus-style term broadening: a description-logic property chain materialises new "
     "relationships as inferred triples, so expansion is performed by a standard reasoner rather than "
     "by heuristic term lists.")

h2("2.6 The Research Gap")
body("Table 1 places the proposed system against the alternatives across seven capabilities. Generic "
     "catalogues and even the strong heritage and music ontologies satisfy interoperability but not the "
     "culturally specific requirements. The gap is a missing model, not a missing tool.")
table("Table 1.", "Capability Comparison of Existing Options Against the Proposed YCDO System",
      ["Capability", "Keyword catalogue", "CIDOC CRM", "Polifonia / Music Meta", "YCDO"],
      [
       ["Models Orisha and ceremony as first-class concepts", "No", "Partial", "No", "Yes"],
       ["Models speech-surrogate rhythm and metric ratio", "No", "No", "Partial", "Yes"],
       ["Models stroke timbre and ensemble role", "No", "No", "No", "Yes"],
       ["Lineage and provenance of the performance", "Partial", "Yes", "Yes", "Yes"],
       ["Query expansion by cultural relationships", "No", "Partial", "Partial", "Yes"],
       ["RDF / SPARQL interoperable, linked-data ready", "No", "Yes", "Yes", "Yes"],
       ["Designed for Yorùbá / African drum traditions", "No", "No", "No", "Yes"],
      ],
      widths=[2.6, 1.05, 0.95, 1.15, 0.75])

# ============================================================================
# 3. METHODOLOGY
# ============================================================================
h1("3. Methodology")

h2("3.1 Research Design")
body("The study follows an ontology-first, design-science approach organised as the six-stage pipeline "
     "in Figure 1, combining the competency-question technique of Grüninger and Fox (1995) with "
     "METHONTOLOGY (Fernández-López, Gómez-Pérez, & Juristo, 1997) and the scenario-based NeOn "
     "methodology (Suárez-Figueroa, Gómez-Pérez, & Fernández-López, 2012), the established practice for "
     "engineering reusable ontologies (Uschold & Gruninger, 1996). The evaluation is a controlled "
     "two-condition comparison: the same corpus, gold standard, and queries are executed against a "
     "triplestore endpoint without reasoning (the keyword baseline) and one with reasoning (the "
     "semantic condition), so the reasoner is the only manipulated variable. All metrics and targets "
     "were fixed before prototype development.")
figure("figures/fig1_pipeline.png", "Figure 1.",
       "The Ontology-Driven Development Pipeline. Competency questions are gathered first and govern "
       "every later phase, including evaluation.", width=5.2)

h2("3.2 Competency Questions")
body("Table 2 lists the six competency questions that define the scope of the ontology and double as "
     "the evaluation instrument (Gómez-Pérez, 2001). They are cultural rather than acoustic — asking "
     "about deity, ceremony, instrument role, rhythmic class, and region — which is exactly what "
     "keyword catalogues cannot express. Each question is answerable as a SPARQL query over the model, "
     "the standard fitness check for an ontology.")
table("Table 2.", "The Six Competency Questions and Their Gold-Standard Relevant Sets",
      ["ID", "Competency question the system must answer", "Relevant records"],
      [
       ["CQ1", "Which patterns are associated with the Orisha Sango?", "8"],
       ["CQ2", "List the ternary-rhythm patterns recorded in Pobè.", "2"],
       ["CQ3", "Which patterns feature the ìyá ìlù as the lead instrument?", "17"],
       ["CQ4", "Which patterns are performed in the Egungun masquerade?", "8"],
       ["CQ5", "Which patterns are associated with Obatala (Orishanla)?", "4"],
       ["CQ6", "Which patterns are connected to Ifa divination (Orunmila)?", "1"],
      ],
      widths=[0.6, 4.55, 1.35])

h2("3.3 Ontology Engineering in Protégé")
body("The Yorùbá Cultural Drum Ontology was authored in the Protégé editor (Musen, 2015) in OWL 2 "
     "(W3C OWL Working Group, 2012). It comprises 11 classes, 17 object properties, and 4 datatype "
     "properties (Table 3), plus a controlled vocabulary of individuals (11 Orisha, 12 ceremonies, 16 "
     "instruments, and 11 regions) curated from the source documentation. The semantically decisive "
     "axiom is a property chain declared on hasOrishaAssociation (Listing 1): a pattern performed in "
     "a ceremony that is dedicated to an Orisha is itself associated with that Orisha. Consistency "
     "and the recognition of the chain were verified with the HermiT reasoner inside Protégé "
     "(Figure 2).")
listing([
  "ycdo:hasOrishaAssociation a owl:ObjectProperty ;",
  "    rdfs:domain ycdo:DrumPattern ;",
  "    rdfs:range  ycdo:Orisha ;",
  "    owl:inverseOf ycdo:associatedPattern ;",
  "    owl:propertyChainAxiom ( ycdo:performedInCeremony ycdo:forOrisha ) .",
])
para("*Listing 1.* The OWL 2 property-chain axiom that infers a pattern's Orisha from its ceremony.",
     space_after=10)
table("Table 3.", "Principal Classes of the Yorùbá Cultural Drum Ontology and Their Key Properties",
      ["Class", "Description", "Key properties"],
      [
       ["DrumPattern", "Canonical drum pattern, the unit of retrieval",
        "hasOrishaAssociation, performedInCeremony, hasRhythmicRatio, leadInstrument, family, hasRecording"],
       ["Recording", "Digitised rendition of a pattern; carries the source citation",
        "recordedInRegion, recordingUri"],
       ["Drummer", "Performer, optionally within an Àyàn lineage", "belongsToLineage, performed"],
       ["Orisha", "Deity in the Yorùbá pantheon", "associatedCeremony, associatedPattern"],
       ["Ceremony", "Ritual or social context of performance", "forOrisha, hasPattern"],
       ["Instrument", "Drum or ensemble role (e.g., ìyá ìlù)", "memberOfEnsemble"],
       ["RhythmicRatio, Region, DrumFamily", "Metric class; place of recording; ensemble family", "—"],
      ],
      widths=[1.15, 2.55, 2.8])
placeholder("Figure 2.",
            "The YCDO Ontology Open in Protégé, With the Property-Chain Axiom Recognised Under the "
            "HermiT Reasoner's Inferred Axioms.",
            "[ INSERT SCREENSHOT: Protégé 5.6 with ontology/ycdo.ttl loaded — Object Properties view "
            "on hasOrishaAssociation showing the property chain, with HermiT running ]")

h2("3.4 Data Collection: The Archival Corpus")
body("The corpus comprises 31 recordings from two published field collections: 12 from Drums of the "
     "Yoruba of Nigeria, recorded by William Bascom at Oyo, Nigeria, in 1951 (Bascom, 1953), and 19 "
     "from Yoruba Drums from Benin, West Africa, recorded by Marcos Branda Lacerda in the Republic of "
     "Benin in 1987 (Lacerda, 1996). Every metadata value was curated from the recordists' own liner "
     "notes under two rules: each value must be traceable to the source documentation (every record "
     "carries a citation with catalogue number and track), and anything the notes do not document is "
     "recorded as null rather than guessed — tempo is documented for only 1 of 31 records, metric "
     "ratio for 4, and neither collection credits individual drummers or lineages, the honest state of "
     "archival metadata. The corpus holds 18 bàtá, 8 dùndún, 3 igbin, and 2 gelede-ensemble patterns. "
     "Audio is not redistributed; each record's recording URI points to the Folkways album page where "
     "the track streams. Critically for the evaluation, six records — the three igbin festival bands, "
     "the two Gelede rhythms, and the Ifa piece — name a ceremony but never a deity, so the "
     "property-chain inference is exercised by genuine catalogue records rather than synthetic "
     "omissions.")

h2("3.5 RDF Population and Standards Alignment")
body("A conversion script transforms the curated corpus into RDF 1.1 triples (W3C, 2014). Generic "
     "descriptive fields map to Dublin Core terms — dct:title, dct:identifier, dct:spatial — (DCMI "
     "Usage Board, 2020), and the event structure aligns to CIDOC CRM: Recording is a subclass of "
     "crm:E73 Information Object, Performance of crm:E7 Activity, Drummer of crm:E21 Person, and "
     "Region of crm:E53 Place (Doerr, 2003). An archive built on YCDO can therefore be harvested by "
     "mainstream heritage aggregators without losing the culturally specific layer. The asserted graph "
     "comprises 743 triples.")

h2("3.6 Deployment: Triplestore With Live Reasoning")
body("The graph is served by Apache Jena Fuseki (Apache Software Foundation, 2024) under the layered "
     "architecture in Figure 3. Two SPARQL 1.1 services (W3C, 2013) are configured over the same "
     "in-memory model. The /ycdo service answers over an inference model driven by Jena's "
     "GenericRuleReasoner with three rule groups — the Orisha property chain, inverse-property "
     "propagation, and sub-property propagation — because Fuseki's built-in OWL reasoner does not "
     "process OWL 2 property chains; the owl:propertyChainAxiom remains in the ontology for Protégé "
     "and full OWL 2 reasoners, and both formulations produce identical inferences (Section 4.1). The "
     "/ycdo-base service answers over the plain asserted graph. An Express service layer queries both "
     "endpoints and serves the React interface — faceted search, pattern detail, a live SPARQL "
     "console, and the evaluation view — marking a triple as inferred when it is present at /ycdo but "
     "absent at /ycdo-base.")
figure("figures/fig3_architecture.png", "Figure 3.",
       "Layered Architecture of the Semantic Retrieval System. The two Fuseki endpoints differ only "
       "in reasoning, forming the controlled comparison; the evaluation harness scores retrieval on "
       "both, live and via an independent script.", width=5.45)

h2("3.7 Retrieval: Faceted Search and Query Expansion")
body("The interface offers faceted navigation over eight dimensions — Orisha, ceremony, rhythmic "
     "ratio, lead instrument, drum family, region, lineage, and validation status — in the style "
     "proven by the Sampo portals (Hyvönen, 2023), plus free-text search. An ontology-expansion "
     "toggle switches the Orisha facet between asserted-only and asserted-plus-inferred values; "
     "because the reasoner has already materialised the inferred triples, expansion costs nothing at "
     "query time. Listing 2 shows CQ5 as SPARQL: the query is identical in both conditions, and the "
     "festival records are returned only when the endpoint reasons.")
listing([
  "PREFIX ycdo: <https://ycdo.org/ontology/>",
  "PREFIX dct:  <http://purl.org/dc/terms/>",
  "SELECT ?code ?title WHERE {",
  "  ?p a ycdo:DrumPattern ; dct:identifier ?code ; dct:title ?title ;",
  "     ycdo:hasOrishaAssociation ycdo:Obatala .",
  "}",
])
para("*Listing 2.* Competency question CQ5 as SPARQL. Against the reasoning endpoint, the igbin "
     "festival records are retrieved although no source record tags them with Obatala.",
     space_after=10)

h2("3.8 Evaluation Protocol")
body("Retrieval is measured against a curator gold standard of relevance judgements fixed per "
     "competency question before evaluation. With Rel the truly relevant records and Ret the returned "
     "set, precision P = |Rel ∩ Ret| / |Ret| and recall R = |Rel ∩ Ret| / |Rel| (Equations 1 and 2), "
     "the F-measure is their harmonic mean F1 = 2PR/(P+R), mean average precision (MAP) summarises the "
     "ordered result lists, and coverage is the proportion of questions answered with full recall "
     "(Manning, Raghavan, & Schütze, 2008). To guard against implementation "
     "bias, the evaluation is reproduced independently of the live system by a standalone script that "
     "loads the same ontology and corpus into rdflib, materialises the OWL 2 RL closure with the owlrl "
     "reasoner, and re-executes the six questions as SPARQL; both harnesses report identical scores. "
     "Targets, fixed in advance, were P ≥ 0.85, R ≥ 0.80, F1 ≥ 0.82, MAP ≥ 0.80, and coverage ≥ 0.90.")

# ============================================================================
# 4. RESULTS
# ============================================================================
h1("4. Results")

h2("4.1 Knowledge Graph and Inference Results")
body("The asserted graph of 743 triples expands to 1,704 under OWL 2 RL materialisation (961 "
     "inferred, including schema-level closure). The substantive inferences are the six deity "
     "associations in Table 4: in each case the catalogue names a ceremony but no deity, and the "
     "property chain supplies the association a culture bearer would assume. Figure 4 renders one "
     "such record as an instance graph.")
table("Table 4.", "Deity Associations Materialised by the Property Chain for Records Whose Liner "
      "Notes Name a Ceremony but No Deity",
      ["Record(s)", "Collection and content", "Documented ceremony", "Inferred Orisha"],
      [
       ["FE4441-01, -02, -03", "Igbin drums, Bands 1–3 (Bascom, Oyo 1951)", "Festival of Orishanla", "Obatala"],
       ["SFW40440-17, -18", "Gelede rhythms (Lacerda, Benin 1987)", "Gelede spectacle", "Iyanla"],
       ["SFW40440-19", "Ifa piece (Lacerda, Benin 1987)", "Ifa divination", "Orunmila"],
      ],
      widths=[1.35, 2.35, 1.6, 1.2])
figure("figures/fig2_instance.png", "Figure 4.",
       "A Real Archival Record (FE4441-01) as an Instance of the Knowledge Graph. Solid edges are "
       "asserted from the liner notes; the dashed edge is materialised by the property chain.", width=4.75)

h2("4.2 Retrieval Evaluation")
body("Table 5 reports the per-question scores for both conditions, and Table 6 compares the macro "
     "results with the pre-registered targets. The keyword baseline answers CQ1–CQ4 perfectly — "
     "where the catalogue documents the queried attribute, keyword retrieval suffices — but collapses "
     "where the archival record is culturally incomplete: it recovers one of four Obatala patterns "
     "(CQ5, recall 0.250) and none of the Orunmila patterns (CQ6), yielding macro recall 0.708 and "
     "coverage 0.667. The semantic condition retrieves every relevant record for every question with "
     "no loss of precision, because the property chain adds only associations licensed by the "
     "ontology; it meets all five targets, while the keyword baseline meets none.")
table("Table 5.", "Per-Question Retrieval Scores: Keyword Baseline (Asserted Only) Versus Semantic "
      "Condition (With Reasoning)",
      ["CQ", "P (kw)", "R (kw)", "F1 (kw)", "AP (kw)", "P (sem)", "R (sem)", "F1 (sem)", "AP (sem)"],
      [
       ["CQ1", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000"],
       ["CQ2", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000"],
       ["CQ3", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000"],
       ["CQ4", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000", "1.000"],
       ["CQ5", "1.000", "0.250", "0.400", "0.250", "1.000", "1.000", "1.000", "1.000"],
       ["CQ6", "0.000", "0.000", "0.000", "0.000", "1.000", "1.000", "1.000", "1.000"],
       ["Macro", "0.833", "0.708", "0.733", "0.708", "1.000", "1.000", "1.000", "1.000"],
      ],
      widths=[0.7, 0.72, 0.72, 0.72, 0.72, 0.72, 0.72, 0.72, 0.72], font_size=9.5)
table("Table 6.", "Macro Results Against the Targets Fixed Before Development",
      ["Metric", "Target", "Keyword baseline", "Semantic (reasoning)"],
      [
       ["Precision", "≥ 0.85", "0.833", "1.000"],
       ["Recall", "≥ 0.80", "0.708", "1.000"],
       ["F-measure", "≥ 0.82", "0.733", "1.000"],
       ["Mean average precision", "≥ 0.80", "0.708", "1.000"],
       ["CQ coverage", "≥ 0.90", "0.667 (4/6)", "1.000 (6/6)"],
      ],
      widths=[1.9, 1.0, 1.7, 1.9])
placeholder("Figure 5.",
            "The Faceted Search Interface With Ontology Expansion Enabled. Inferred Orisha "
            "associations are marked with a dashed chip and a superscript plus.",
            "[ INSERT SCREENSHOT: the Search tab at http://localhost:4000 filtered to Orisha = "
            "Obatala with the expansion toggle on, showing the three igbin festival records with "
            "dashed inferred chips ]")

# ============================================================================
# 5. DISCUSSION
# ============================================================================
h1("5. Discussion")
body("*Objective 1 — an interoperable metadata structure.* The YCDO schema demonstrably carries real "
     "archival metadata: 31 records from two collections recorded 36 years apart, in two countries, "
     "were represented without loss, including their sparsity. Because descriptive fields map to "
     "Dublin Core and event structure to CIDOC CRM, the graph is harvestable by mainstream "
     "aggregators — the interoperability half of Table 1 — while adding the cultural half on which "
     "generic standards fail.")
body("*Objective 2 — semantic search for cultural retrieval.* The faceted interface retrieves by "
     "deity, ceremony, rhythmic class, ensemble role, and region — the concepts curators and culture "
     "bearers actually ask in (Table 2). The evaluation shows this is not cosmetic: a keyword "
     "catalogue answers such queries only when the cataloguer happened to record the attribute, and "
     "two of the six questions are answerable only semantically.")
body("*Objective 3 — inference-backed retrieval.* The property chain is where the system exceeds what "
     "any keyword system could achieve on the same data. The baseline's failures are not artefacts: "
     "Bascom's 1951 notes genuinely never tag the igbin festival bands with Obatala, and Lacerda's "
     "1987 notes never tag the Ifa piece with Orunmila. The 0.292 recall gap closed by reasoning is "
     "therefore a measure of real cultural knowledge restored to the catalogue. This is consistent "
     "with, and stronger than, the gains reported for ontology-based expansion in general-purpose "
     "retrieval (Kumar & Sharma, 2023; Allahim et al., 2025), because a description-logic chain adds "
     "only entailed associations, so recall improves with no precision cost — on this corpus, to "
     "ceiling.")
body("*Objective 4 — accessible digital preservation.* The full stack is open source, runs on "
     "commodity hardware with standard tools, and the evaluation is reproducible by a single script; "
     "the barrier to adoption by a Nigerian institution is organisational, not technical. The same "
     "architecture can be re-pointed, with a new vocabulary, at other Nigerian traditions such as the "
     "Igbo ogene or Hausa kalangu.")
body("*Limitations.* The corpus is small (31 records), so the ceiling scores establish that reasoning "
     "recovers all documented-but-untagged associations in these two collections, not that 1.000 "
     "recall would survive a corpus of thousands. The gold standard was constructed from the same "
     "liner notes by the research team; independent judgements from master drummers and curators are "
     "the necessary next step. The lineage facet is empty because neither source collection credits "
     "individual Àyàn drummers — a real limitation of archival records that the ontology can "
     "represent but the sources cannot fill. Finally, a semantic archive is only as durable as the "
     "institution maintaining its endpoint, which is why the work is argued as shared national "
     "infrastructure rather than a single project.")

# ============================================================================
# 6. CONCLUSION
# ============================================================================
h1("6. Conclusion")
body("Digitising a drum archive preserves its sound but not its meaning unless the metadata captures "
     "the tradition's concepts. This paper presented a semantic retrieval system for Yorùbá cultural "
     "drum archives: the YCDO ontology engineered from competency questions in Protégé, a Dublin Core "
     "and CIDOC CRM aligned schema, an RDF knowledge graph of 31 documented Folkways recordings served "
     "by Apache Jena Fuseki with live rule reasoning, and faceted semantic search over SPARQL. A "
     "single OWL 2 property-chain axiom recovered the deity associations of six genuine archival "
     "records, lifting macro recall from 0.708 to 1.000 and coverage from 4/6 to 6/6 against a curator "
     "gold standard, exceeding all pre-registered targets. Future work will scale knowledge-graph "
     "population from further archives, obtain independent relevance judgements from master drummers "
     "and curators, link the graph to the linked open data cloud, and extend the vocabulary to other "
     "Nigerian drum and oral traditions. Nigerian heritage institutions are encouraged to adopt an "
     "open, standards-aligned semantic layer as shared national infrastructure for cultural big data, "
     "rather than isolated keyword catalogues.")

# ============================================================================
# REFERENCES (APA 6th; heading centered, not bolded; doi:xxxx format)
# ============================================================================
para("References", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=14, space_after=8)

REFS = [
 "Achichi, M., Lisena, P., Todorov, K., Troncy, R., & Delahousse, J. (2018). DOREMUS: A graph of "
 "linked musical works. In D. Vrandečić et al. (Eds.), *The Semantic Web – ISWC 2018* (pp. 3–19). "
 "Cham: Springer. doi:10.1007/978-3-030-00668-6_1",

 "Allahim, A., Cherif, A., & Imine, A. (2025). Semantic approaches for query expansion: Taxonomy, "
 "challenges, and future research directions. *PeerJ Computer Science, 11*, e2664. "
 "doi:10.7717/peerj-cs.2664",

 "Apache Software Foundation. (2024). *Apache Jena Fuseki* (Version 5) [Computer software]. "
 "Retrieved from https://jena.apache.org/documentation/fuseki2/",

 "Bascom, W. (1953). *Drums of the Yoruba of Nigeria* [Album liner notes]. Ethnic Folkways Library "
 "FE 4441. New York, NY: Folkways Records.",

 "Cornelis, O., Lesaffre, M., Moelants, D., & Leman, M. (2010). Access to ethnic music: Advances "
 "and perspectives in content-based music information retrieval. *Signal Processing, 90*(4), "
 "1008–1031. doi:10.1016/j.sigpro.2009.06.020",

 "DCMI Usage Board. (2020). *DCMI metadata terms*. Dublin Core Metadata Initiative. Retrieved from "
 "https://www.dublincore.org/specifications/dublin-core/dcmi-terms/",

 "de Berardinis, J., Meroño-Peñuela, A., Poltronieri, A., & Presutti, V. (2023a). ChoCo: A chord "
 "corpus and a data transformation workflow for musical harmony knowledge graphs. *Scientific "
 "Data, 10*, 641. doi:10.1038/s41597-023-02410-w",

 "de Berardinis, J., Carriero, V. A., Meroño-Peñuela, A., Poltronieri, A., & Presutti, V. (2023b). "
 "The Music Meta ontology: A flexible semantic model for the interoperability of music metadata. "
 "In *Proceedings of the 24th International Society for Music Information Retrieval Conference "
 "(ISMIR 2023)*. Milan, Italy: ISMIR.",

 "de Berardinis, J., Carriero, V. A., Jain, N., Lazzari, N., Meroño-Peñuela, A., Poltronieri, A., "
 "& Presutti, V. (2023c). The Polifonia Ontology Network: Building a semantic backbone for musical "
 "heritage. In T. R. Payne et al. (Eds.), *The Semantic Web – ISWC 2023* (pp. 302–322). Cham: "
 "Springer. doi:10.1007/978-3-031-47243-5_17",

 "Doerr, M. (2003). The CIDOC Conceptual Reference Model: An ontological approach to semantic "
 "interoperability of metadata. *AI Magazine, 24*(3), 75–92. doi:10.1609/aimag.v24i3.1720",

 "Durojaye, C., Fink, L., Roeske, T., Wald-Fuhrmann, M., & Larrouy-Maestri, P. (2021). Perception "
 "of Nigerian dùndún talking drum performances as speech-like vs. music-like: The role of "
 "familiarity and acoustic cues. *Frontiers in Psychology, 12*, 652673. "
 "doi:10.3389/fpsyg.2021.652673",

 "Durojaye, C., Knowles, K. L., Patten, K. J., Garcia, M. J., & McBeath, M. K. (2021). When music "
 "speaks: An acoustic study of the speech surrogacy of the Nigerian dùndún talking drum. "
 "*Frontiers in Communication, 6*, 652690. doi:10.3389/fcomm.2021.652690",

 "Euba, A. (1990). *Yoruba drumming: The dùndún tradition*. Bayreuth, Germany: Bayreuth African "
 "Studies.",

 "Europeana Foundation. (2017). *Definition of the Europeana Data Model (EDM), v5.2.8*. Retrieved "
 "from https://pro.europeana.eu/page/edm-documentation",

 "Fan, T., Wang, H., & Hodel, T. (2023). CICHMKG: A large-scale and comprehensive Chinese "
 "intangible cultural heritage multimodal knowledge graph. *Heritage Science, 11*, 115. "
 "doi:10.1186/s40494-023-00927-2",

 "Fernández-López, M., Gómez-Pérez, A., & Juristo, N. (1997). METHONTOLOGY: From ontological art "
 "towards ontological engineering. In *Proceedings of the AAAI-97 Spring Symposium on Ontological "
 "Engineering* (pp. 33–40). Stanford, CA: AAAI Press.",

 "Gómez-Pérez, A. (2001). Evaluation of ontologies. *International Journal of Intelligent Systems, "
 "16*(3), 391–409. doi:10.1002/1098-111X(200103)16:3<391::AID-INT1014>3.0.CO;2-2",

 "González, M., & Oludare, O. (2021). The speech surrogacy systems of the Yoruba dùndún and bàtá "
 "drums: On the interface between organology and phonology. *Frontiers in Communication, 6*, "
 "652542. doi:10.3389/fcomm.2021.652542",

 "Grüninger, M., & Fox, M. S. (1995). Methodology for the design and evaluation of ontologies. In "
 "*Proceedings of the IJCAI-95 Workshop on Basic Ontological Issues in Knowledge Sharing*. "
 "Montreal, Canada.",

 "Hassan, J. A., Odejobi, O. A., Ogunfolakan, B. A., & Adejuwon, A. (2013). Ontology engineering "
 "in Yorùbá cultural heritage domain. *African Journal of Computing & ICT, 6*(5), 181–197.",

 "Hyvönen, E. (2023). Digital humanities on the Semantic Web: Sampo model and portal series. "
 "*Semantic Web, 14*(4), 729–744. doi:10.3233/SW-223034",

 "International Library of African Music. (2024). *ILAM collections*. Rhodes University. Retrieved "
 "from https://www.ru.ac.za/ilam/",

 "Kumar, R., & Sharma, S. C. (2023). Hybrid optimization and ontology-based semantic model for "
 "efficient text-based information retrieval. *The Journal of Supercomputing, 79*, 2251–2280. "
 "doi:10.1007/s11227-022-04708-9",

 "Lacerda, M. B. (1996). *Yoruba drums from Benin, West Africa* [Album liner notes]. Smithsonian "
 "Folkways SF 40440. Washington, DC: Smithsonian Folkways Recordings.",

 "Liang, Y., Xie, B., Tan, W., & Zhang, Q. (2025). Ontology-based construction of embroidery "
 "intangible cultural heritage knowledge graph: A case study of Qingyang sachets. *PLOS ONE, "
 "20*(1), e0317447. doi:10.1371/journal.pone.0317447",

 "Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to information retrieval*. "
 "Cambridge, England: Cambridge University Press.",

 "Musen, M. A. (2015). The Protégé project: A look back and a look ahead. *AI Matters, 1*(4), "
 "4–12. doi:10.1145/2757001.2757003",

 "Raimond, Y., Abdallah, S. A., Sandler, M., & Giasson, F. (2007). The Music Ontology. In "
 "*Proceedings of the 8th International Conference on Music Information Retrieval (ISMIR 2007)* "
 "(pp. 417–422). Vienna, Austria: ISMIR.",

 "Raphael-Ogbe, O. G., Ajayi, O. O., & Ayegbusi, O. A. (2026). YorubaDrum Notation Language "
 "(YDNL): A software framework for encoding and preserving Yorùbá polyrhythmic music. Paper "
 "presented at the 1st International Conference on Emerging Computing Applications and "
 "Technologies (ECAT'26), Akure, Nigeria.",

 "Ren, K., & Lam, J. F. I. (2026). Knowledge graph-driven digital preservation of intangible "
 "cultural heritage: A cross-cultural comparative study of Chinese and Western implementation "
 "paradigms. *Humanities and Social Sciences Communications, 13*, 147. "
 "doi:10.1057/s41599-025-06186-9",

 "Suárez-Figueroa, M. C., Gómez-Pérez, A., & Fernández-López, M. (2012). The NeOn methodology for "
 "ontology engineering. In M. C. Suárez-Figueroa et al. (Eds.), *Ontology engineering in a "
 "networked world* (pp. 9–34). Berlin, Germany: Springer. doi:10.1007/978-3-642-24794-1_2",

 "UNESCO. (2003). *Convention for the safeguarding of the intangible cultural heritage*. Paris, "
 "France: UNESCO. Retrieved from https://ich.unesco.org/en/convention",

 "Uschold, M., & Gruninger, M. (1996). Ontologies: Principles, methods and applications. *The "
 "Knowledge Engineering Review, 11*(2), 93–136. doi:10.1017/S0269888900007797",

 "Villepastour, A. (2010). *Ancient text messages of the Yorùbá bàtá drum: Cracking the code*. "
 "Farnham, England: Ashgate.",

 "W3C. (2013). *SPARQL 1.1 query language* (W3C Recommendation). Retrieved from "
 "https://www.w3.org/TR/sparql11-query/",

 "W3C. (2014). *RDF 1.1 concepts and abstract syntax* (W3C Recommendation). Retrieved from "
 "https://www.w3.org/TR/rdf11-concepts/",

 "W3C OWL Working Group. (2012). *OWL 2 Web Ontology Language document overview* (2nd ed., W3C "
 "Recommendation). Retrieved from https://www.w3.org/TR/owl2-overview/",
]

for ref in REFS:
    p = para(space_after=2, hanging=True)
    runs(p, ref, size=11)

out = "ECAT-2026-0036_Camera_Ready_Yoruba_Drum_Semantic_Retrieval.docx"
doc.save(out)
print("saved", out)
