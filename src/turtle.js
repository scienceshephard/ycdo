// turtle.js
// A deliberately small Turtle reader covering the subset used by ycdo.ttl:
// @prefix declarations, the `a` keyword, prefixed names, <iri> tokens, string
// literals and integers, and the ; , . separators. The ontology file is
// authored with spaces around punctuation so a whitespace tokeniser suffices.

const RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#";

export function parseTurtle(text) {
  const prefixes = {};
  const triples = [];
  // strip comments
  const clean = text
    .split("\n")
    .map((line) => {
      // remove # comments but keep # inside <...> or "..."
      let out = "", inStr = false, inIri = false;
      for (let i = 0; i < line.length; i++) {
        const c = line[i];
        if (c === '"' && !inIri) inStr = !inStr;
        if (c === "<" && !inStr) inIri = true;
        if (c === ">" && !inStr) inIri = false;
        if (c === "#" && !inStr && !inIri) break;
        out += c;
      }
      return out;
    })
    .join("\n");

  const tokens = clean.match(/<[^>]*>|"(?:[^"\\]|\\.)*"|[^\s]+/g) || [];

  function expand(tok) {
    if (tok === "a") return { v: RDF + "type", t: "iri" };
    if (tok[0] === "<") return { v: tok.slice(1, -1), t: "iri" };
    if (tok[0] === '"') return { v: tok.slice(1, -1), t: "literal" };
    if (/^-?\d+(\.\d+)?$/.test(tok)) return { v: tok, t: "literal" };
    const idx = tok.indexOf(":");
    if (idx >= 0) {
      const pfx = tok.slice(0, idx + 1);
      const local = tok.slice(idx + 1);
      const base = prefixes[pfx];
      if (base !== undefined) return { v: base + local, t: "iri" };
    }
    return { v: tok, t: "literal" };
  }

  let i = 0;
  while (i < tokens.length) {
    const t = tokens[i];
    if (t === "@prefix") {
      const pfx = tokens[i + 1];
      const iri = tokens[i + 2].slice(1, -1);
      prefixes[pfx] = iri;
      i += 4; // @prefix pfx: <iri> .
      continue;
    }
    // statement: subject (predicate objectList (; ...)* ) .
    const subject = expand(t);
    i += 1;
    let predicate = null;
    while (i < tokens.length && tokens[i] !== ".") {
      if (tokens[i] === ";") { i += 1; continue; }
      if (tokens[i] === ",") { i += 1; } // same predicate, next object
      else { predicate = expand(tokens[i]); i += 1; }
      const object = expand(tokens[i]);
      i += 1;
      triples.push({ s: subject.v, p: predicate.v, o: object.v, oType: object.t });
    }
    i += 1; // skip '.'
  }
  return { prefixes, triples };
}
