// server/index.js — REST + SPARQL service over the YCDO knowledge graph.
import express from "express";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { existsSync } from "node:fs";
import { loadCore } from "../src/index.js";
import { NS } from "../src/store.js";
import { runSparql } from "../src/sparql.js";
import { evaluate } from "../src/metrics.js";
import { patternDetail, ontologySummary } from "../src/view.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");

const core = loadCore({
  ttlPath: path.join(root, "ontology/ycdo.ttl"),
  corpusPath: path.join(root, "data/corpus.json"),
  goldPath: path.join(root, "ontology/gold-standard.json"),
});

const app = express();
app.use(express.json());

app.get("/api/stats", (_req, res) => res.json(core.stats));
app.get("/api/facets", (_req, res) => res.json({ facets: core.facets }));
app.get("/api/gold", (_req, res) => res.json(core.gold));
app.get("/api/ontology", (_req, res) => res.json(ontologySummary(core.store)));

app.post("/api/search", (req, res) => {
  try { res.json(core.search(req.body || {})); }
  catch (e) { res.status(400).json({ error: String(e.message || e) }); }
});

app.get("/api/patterns/:code", (req, res) => {
  const pid = NS.id + req.params.code;
  if (!core.store.match(pid, NS.rdf + "type", NS.ycdo + "DrumPattern").length)
    return res.status(404).json({ error: "pattern not found" });
  res.json(patternDetail(core.store, pid));
});

app.post("/api/sparql", (req, res) => {
  try { res.json(runSparql(core.store, (req.body && req.body.query) || "")); }
  catch (e) { res.status(400).json({ error: String(e.message || e) }); }
});

app.get("/api/evaluation", (_req, res) => {
  res.json({
    semantic: evaluate(core.index, core.gold, { forceExpand: true }),
    keyword: evaluate(core.index, core.gold, { forceExpand: false }),
    configured: evaluate(core.index, core.gold),
  });
});

// serve built web app if present
const dist = path.join(root, "web", "dist");
if (existsSync(dist)) {
  app.use(express.static(dist));
  app.get("*", (_req, res) => res.sendFile(path.join(dist, "index.html")));
}

const PORT = process.env.PORT || 4000;
app.listen(PORT, () => console.log(`YCDO semantic retrieval API on http://localhost:${PORT}`));
