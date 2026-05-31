// Thin client for the YCDO API.
const j = (r) => r.json();

export const api = {
  stats: () => fetch("/api/stats").then(j),
  facets: () => fetch("/api/facets").then(j),
  gold: () => fetch("/api/gold").then(j),
  ontology: () => fetch("/api/ontology").then(j),
  evaluation: () => fetch("/api/evaluation").then(j),
  pattern: (code) => fetch(`/api/patterns/${code}`).then(j),
  search: (body) =>
    fetch("/api/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(j),
  sparql: (query) =>
    fetch("/api/sparql", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ query }) }).then(j),
};
