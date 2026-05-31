// Deterministic generator for a demonstration corpus of Yoruba cultural drum
// archive records. Run with: node data/gen_corpus.mjs > data/corpus.json
// The metadata (Orisha, ceremony, region, lineage, ratio, instrument) is what
// the semantic retrieval system indexes and queries.

const ORISHA = {
  Sango:   { ceremony: "Sango-Worship",      family: "Bata",   regions: ["Oyo", "Osun"] },
  Ogun:    { ceremony: "Ogun-Festival",      family: "Dundun", regions: ["Ondo", "Ekiti"] },
  Osun:    { ceremony: "Osun-Festival",      family: "Bata",   regions: ["Osun"] },
  Yemoja:  { ceremony: "Yemoja-Rite",        family: "Bata",   regions: ["Lagos", "Ogun"] },
  Obatala: { ceremony: "Obatala-Worship",    family: "Dundun", regions: ["Oyo", "Ekiti"] },
  Egungun: { ceremony: "Egungun-Masquerade", family: "Bata",   regions: ["Oyo", "Ogun"] },
  Oya:     { ceremony: "Oya-Rite",           family: "Bata",   regions: ["Ondo"] },
  Orunmila:{ ceremony: "Ifa-Divination",     family: "Dundun", regions: ["Osun", "Oyo"] },
  Eshu:    { ceremony: "Eshu-Invocation",    family: "Dundun", regions: ["Lagos"] },
};

const LINEAGES = {
  "Ayan-Agalu": ["Alhaji Adewale Ayinla", "Rasaki Ayanwale"],
  "Ayan-Tewe":  ["Lamidi Ayankunle", "Tunde Ayanyemi"],
  "Ayan-Bisi":  ["Saka Ayandele", "Bisi Ayanniyi"],
  "Ayan-Lekan": ["Lekan Ayanleke", "Wasiu Ayanaani"],
};

const BATA_LEAD   = ["iya-ilu", "omele-abo"];
const DUNDUN_LEAD = ["iya-ilu-dundun", "gangan", "gudugudu"];
const RATIOS      = ["3:4", "3:8", "4:12", "2:3", "12:8"];
const OCCASION    = ["festival", "initiation", "funeral", "naming", "palace", "secular"];

function pick(arr, i) { return arr[i % arr.length]; }

const orishaNames = Object.keys(ORISHA);
const lineageNames = Object.keys(LINEAGES);

const patterns = [];
let n = 0;
for (let i = 0; i < 20; i++) {
  const orisha = pick(orishaNames, i);
  const meta = ORISHA[orisha];
  const family = meta.family;
  const lineageName = pick(lineageNames, i + (i % 2));
  const drummers = LINEAGES[lineageName];
  const drummer = pick(drummers, i);
  const region = pick(meta.regions, i);
  const lead = family === "Bata" ? pick(BATA_LEAD, i) : pick(DUNDUN_LEAD, i);
  const ratio = pick(RATIOS, i + 1);
  const occasion = pick(OCCASION, i);
  // A subset of patterns intentionally omit the direct Orisha tag and carry
  // only the ceremony link, so that ontology query expansion changes results.
  const directOrisha = i % 4 !== 0;
  n += 1;
  const id = "DP-" + String(1000 + n);
  const cycle = ratio.startsWith("12") ? 12 : ratio.startsWith("4") ? 12 : ratio.startsWith("3") ? (ratio.endsWith("8") ? 8 : 12) : 6;
  patterns.push({
    pattern_id: id,
    title: `${orisha} ${family === "Bata" ? "salute" : "praise"} (${lead})`,
    family,
    tempo_bpm: 96 + (i * 4) % 60,
    metric_ratio: ratio,
    cultural_annotation: {
      orisha_id: directOrisha ? orisha : null,
      ceremony: meta.ceremony,
      occasion,
      regional_variant: region,
      lineage: lineageName,
      source_drummer_id: drummer,
      lead_instrument: lead,
      validation_status: i % 5 === 0 ? "master-validated" : (i % 2 ? "faculty-reviewed" : "draft"),
      recording_uri: `corpus/${id}.wav`,
    },
    rhythmic_layers: [
      {
        layer_id: `${id}-L1`, instrument_role: lead, pulse_unit: "semiquaver",
        metric_cycle_length: cycle, offset_pulses: 0,
        stroke_events: [
          { event_id: `${id}-E1`, pulse_position: 1, stroke_type: "open",  pitch_register: "high", duration_pulses: 1, dynamics: "f",  pitch_glide: null },
          { event_id: `${id}-E2`, pulse_position: 3, stroke_type: "muted", pitch_register: "mid",  duration_pulses: 1, dynamics: "mf", pitch_glide: null },
          { event_id: `${id}-E3`, pulse_position: 5, stroke_type: "slap",  pitch_register: "low",  duration_pulses: 1, dynamics: "mf", pitch_glide: null },
          { event_id: `${id}-E4`, pulse_position: 9, stroke_type: "open",  pitch_register: "glide", duration_pulses: 2, dynamics: "f",
            pitch_glide: { start_register: "mid", end_register: "high", glide_direction: "ascending", duration_pulses: 2 } },
        ],
      },
      {
        layer_id: `${id}-L2`, instrument_role: family === "Bata" ? "omele-ako" : "kerikeri", pulse_unit: "semiquaver",
        metric_cycle_length: 8, offset_pulses: 0,
        stroke_events: [
          { event_id: `${id}-F1`, pulse_position: 1, stroke_type: "open", pitch_register: "low", duration_pulses: 1, dynamics: "mp", pitch_glide: null },
          { event_id: `${id}-F2`, pulse_position: 5, stroke_type: "open", pitch_register: "low", duration_pulses: 1, dynamics: "mp", pitch_glide: null },
        ],
      },
    ],
  });
}

process.stdout.write(JSON.stringify({ ontology: "YCDO", version: "1.0", patterns }, null, 2));
