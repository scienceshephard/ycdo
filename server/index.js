// server/index.js — REST + SPARQL service over the YCDO knowledge graph.
//
// All semantic work (storage, OWL reasoning, SPARQL) happens in Apache Jena
// Fuseki; this layer only queries it and keeps the presentation logic. Two
// services are configured in fuseki/ycdo-config.ttl: /ycdo answers over the
// inference model and /ycdo-base over the plain asserted triples. Comparing the
// two is the keyword-versus-semantic condition reported in the paper.
//
// Start Fuseki first:  fuseki/run.sh
// Then:                npm run server
import express from "express";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { existsSync, readFileSync } from "node:fs";
import { sparql, buildIndex, patternDetail, ontologySummary, stats, shorten }
  from "./fuseki.js";
import { FACETS, search, evaluate } from "./search.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");

// Prefer the real-corpus gold standard; fall back to the legacy synthetic one.
const goldPath = ["ontology/gold-standard-real.json", "ontology/gold-standard.json"]
  .map((p) => path.join(root, p)).find(existsSync);
const gold = JSON.parse(readFileSync(goldPath, "utf8"));

let index = null;   // cached pattern index, built from Fuseki at start-up

async function ready() {
  if (!index) index = await buildIndex();
  return index;
}

const app = express();
app.use(express.json());

// Any Fuseki failure surfaces as one clear message rather than a stack trace.
const guard = (fn) => async (req, res) => {
  try { await fn(req, res); }
  catch (e) {
    const msg = String(e.message || e);
    const down = /ECONNREFUSED|fetch failed/i.test(msg);
    res.status(down ? 503 : 400).json({
      error: down
        ? "Cannot reach Fuseki at " + (process.env.FUSEKI_URL || "http://localhost:3030") +
          ". Start it with fuseki/run.sh, then reload."
        : msg,
    });
  }
};

app.get("/api/stats", guard(async (_req, res) =>
  res.json(await stats((await ready()).length))));

app.get("/api/facets", (_req, res) => res.json({ facets: FACETS }));
app.get("/api/gold", (_req, res) => res.json(gold));

app.get("/api/ontology", guard(async (_req, res) =>
  res.json(await ontologySummary())));

app.post("/api/search", guard(async (req, res) =>
  res.json(search(await ready(), req.body || {}))));

app.get("/api/patterns/:code", guard(async (req, res) => {
  const detail = await patternDetail(req.params.code);
  if (!detail) return res.status(404).json({ error: "pattern not found" });
  res.json(detail);
}));

// Pass a SELECT through to the reasoning endpoint, reshaped to {vars, rows}
// with prefixed names, which is what the web console renders.
app.post("/api/sparql", guard(async (req, res) => {
  const out = await sparql((req.body && req.body.query) || "");
  const vars = (out.head && out.head.vars) || [];
  const rows = ((out.results && out.results.bindings) || []).map((b) => {
    const row = {};
    for (const v of vars) row[v] = b[v] ? shorten(b[v].value) : "";
    return row;
  });
  res.json({ vars, rows });
}));

app.get("/api/evaluation", guard(async (_req, res) => {
  const idx = await ready();
  res.json({
    semantic: evaluate(idx, gold, { forceExpand: true }),
    keyword: evaluate(idx, gold, { forceExpand: false }),
    configured: evaluate(idx, gold),
  });
}));

// serve built web app if present
const dist = path.join(root, "web", "dist");
if (existsSync(dist)) {
  app.use(express.static(dist));
  app.get("*", (_req, res) => res.sendFile(path.join(dist, "index.html")));
}

const PORT = process.env.PORT || 4000;
app.listen(PORT, () => {
  console.log(`YCDO semantic retrieval API on http://localhost:${PORT}`);
  console.log(`gold standard: ${path.relative(root, goldPath)}`);
  buildIndex()
    .then((i) => { index = i; console.log(`indexed ${i.length} patterns from Fuseki`); })
    .catch(() => console.warn(
      "WARNING: Fuseki unreachable. Start it with fuseki/run.sh — API calls will 503."));
});
