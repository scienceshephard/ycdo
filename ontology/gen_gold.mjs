// Generates ontology/gold-standard.json from the corpus ground truth.
// Relevance is computed from the TRUE Orisha (the ceremony association is
// authoritative even where the catalogue record omitted the direct tag), so a
// search WITHOUT expansion will under-recall and a search WITH expansion will
// recover the full relevant set. Run: node ontology/gen_gold.mjs > gold-standard.json
import { readFileSync } from "node:fs";

const corpus = JSON.parse(readFileSync(new URL("../data/corpus.json", import.meta.url)));

const ceremonyOrisha = {
  "Sango-Worship": "Sango", "Ogun-Festival": "Ogun", "Osun-Festival": "Osun",
  "Yemoja-Rite": "Yemoja", "Obatala-Worship": "Obatala", "Egungun-Masquerade": "Egungun",
  "Oya-Rite": "Oya", "Ifa-Divination": "Orunmila", "Eshu-Invocation": "Eshu",
};
const trueOrisha = (p) => p.cultural_annotation.orisha_id || ceremonyOrisha[p.cultural_annotation.ceremony];
const regionLabel = (p) => `${p.cultural_annotation.regional_variant} State`;
const codes = (fn) => corpus.patterns.filter(fn).map((p) => p.pattern_id);

const cqs = [
  {
    id: "CQ1",
    question: "Which patterns are associated with the Orisha Sango?",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern ?title WHERE {\n  ?pattern a ycdo:DrumPattern ;\n           dc:title ?title ;\n           ycdo:hasOrishaAssociation ycdo:Sango .\n}",
    query: { filters: { orisha: ["Sango"] }, expand: true },
    relevant: codes((p) => trueOrisha(p) === "Sango"),
  },
  {
    id: "CQ2",
    question: "List all patterns in a 3:4 ratio recorded in Oyo State.",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern WHERE {\n  ?pattern a ycdo:DrumPattern ;\n           ycdo:hasRhythmicRatio ycdo:Ratio-3-4 ;\n           ycdo:hasRecording ?rec .\n  ?rec ycdo:recordedInRegion ycdo:Oyo .\n}",
    query: { filters: { ratio: ["3:4"], region: ["Oyo State"] }, expand: false },
    relevant: codes((p) => p.metric_ratio === "3:4" && regionLabel(p) === "Oyo State"),
  },
  {
    id: "CQ3",
    question: "Which patterns feature the Iya Ilu as the lead instrument?",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern WHERE {\n  ?pattern ycdo:leadInstrument ycdo:iya-ilu .\n}",
    query: { filters: { instrument: ["Iya Ilu"] }, expand: false },
    relevant: codes((p) => p.cultural_annotation.lead_instrument === "iya-ilu"),
  },
  {
    id: "CQ4",
    question: "Which patterns are performed in the Ogun Festival?",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern WHERE {\n  ?pattern ycdo:performedInCeremony ycdo:Ogun-Festival .\n}",
    query: { filters: { ceremony: ["Ogun Festival"] }, expand: false },
    relevant: codes((p) => p.cultural_annotation.ceremony === "Ogun-Festival"),
  },
  {
    id: "CQ5",
    question: "Find patterns performed within the Ayan Agalu lineage.",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern ?drummer WHERE {\n  ?pattern ycdo:performedBy ?drummer .\n  ?drummer ycdo:belongsToLineage ycdo:Ayan-Agalu .\n}",
    query: { filters: { lineage: ["Ayan Agalu"] }, expand: false },
    relevant: codes((p) => p.cultural_annotation.lineage === "Ayan-Agalu"),
  },
  {
    id: "CQ6",
    question: "Which patterns are associated with Osun across regions?",
    sparql: "PREFIX ycdo: <https://ycdo.org/ontology/>\nSELECT ?pattern WHERE {\n  ?pattern ycdo:hasOrishaAssociation ycdo:Osun .\n}",
    query: { filters: { orisha: ["Osun"] }, expand: true },
    relevant: codes((p) => trueOrisha(p) === "Osun"),
  },
];

process.stdout.write(JSON.stringify({ competency_questions: cqs }, null, 2));
