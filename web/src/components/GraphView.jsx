import React from "react";

const KIND_STYLE = {
  pattern: { fill: "#1a2342", stroke: "#0e1733", text: "#fff" },
  orisha: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  ceremony: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  instrument: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  ratio: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  drummer: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  recording: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  region: { fill: "#f6efe1", stroke: "#c5882a", text: "#7a5410" },
  lineage: { fill: "#f6efe1", stroke: "#c5882a", text: "#7a5410" },
  family: { fill: "#ece8f7", stroke: "#7d6fb0", text: "#3f3568" },
  class: { fill: "#e7f0e9", stroke: "#3f6b46", text: "#2f5436" },
};

export default function GraphView({ graph }) {
  if (!graph || !graph.nodes.length) return null;
  const W = 600, H = 470, cx = W / 2, cy = H / 2;
  const focal = graph.nodes.find((n) => n.kind === "pattern") || graph.nodes[0];

  const connectedToFocal = new Set();
  graph.edges.forEach((e) => {
    if (e.from === focal.id) connectedToFocal.add(e.to);
    if (e.to === focal.id) connectedToFocal.add(e.from);
  });
  const first = graph.nodes.filter((n) => n.id !== focal.id && connectedToFocal.has(n.id));
  const second = graph.nodes.filter((n) => n.id !== focal.id && !connectedToFocal.has(n.id));

  const pos = {};
  pos[focal.id] = { x: cx, y: cy };
  const rx = 198, ry = 170;
  first.forEach((n, i) => {
    const a = (-Math.PI / 2) + (i * 2 * Math.PI) / first.length;
    pos[n.id] = { x: cx + rx * Math.cos(a), y: cy + ry * Math.sin(a) };
  });
  second.forEach((n) => {
    const parent = graph.edges.find((e) => e.to === n.id && pos[e.from]) || graph.edges.find((e) => e.from === n.id && pos[e.to]);
    const pid = parent ? (pos[parent.from] ? parent.from : parent.to) : focal.id;
    const p = pos[pid] || { x: cx, y: cy };
    const dx = p.x - cx, dy = p.y - cy, len = Math.hypot(dx, dy) || 1;
    pos[n.id] = { x: p.x + (dx / len) * 78, y: p.y + (dy / len) * 58 };
  });

  const nodeW = (n) => Math.min(132, Math.max(72, (n.label.length * 6.6) + 20));
  const NH = 40;
  // clamp horizontal positions so wide nodes stay inside the canvas
  Object.values(pos).forEach((p) => { p.x = Math.max(74, Math.min(W - 74, p.x)); });

  return (
    <div className="graph-card">
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ display: "block" }}>
        <defs>
          <marker id="g-arrow" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto">
            <path d="M0,0 L7,3 L0,6 Z" fill="#7d6fb0" />
          </marker>
        </defs>
        {graph.edges.map((e, i) => {
          const a = pos[e.from], b = pos[e.to];
          if (!a || !b) return null;
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
          return (
            <g key={i}>
              <line x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                stroke={e.inferred ? "#3f6b46" : "#7d6fb0"} strokeWidth="1.4"
                strokeDasharray={e.dashed || e.inferred ? "5,4" : "0"} markerEnd="url(#g-arrow)" />
              <rect x={mx - e.label.length * 3.1 - 3} y={my - 8} width={e.label.length * 6.2 + 6} height="14" fill="#f5f0e6" opacity="0.9" rx="3" />
              <text x={mx} y={my + 3} textAnchor="middle" fontSize="10" fontFamily="IBM Plex Mono, monospace"
                fill={e.inferred ? "#3f6b46" : "#5b5184"} fontStyle="italic">{e.label}{e.inferred ? " ⁺" : ""}</text>
            </g>
          );
        })}
        {graph.nodes.map((n) => {
          const p = pos[n.id]; if (!p) return null;
          const st = KIND_STYLE[n.kind] || KIND_STYLE.instrument;
          const w = nodeW(n);
          return (
            <g key={n.id}>
              <rect x={p.x - w / 2} y={p.y - NH / 2} width={w} height={NH} rx="9"
                fill={st.fill} stroke={st.stroke} strokeWidth={n.kind === "pattern" ? 2 : 1.4} />
              <text x={p.x} y={p.y - 2} textAnchor="middle" fontSize="12.5" fontWeight={n.kind === "pattern" ? 700 : 600}
                fontFamily="IBM Plex Mono, monospace" fill={st.text}>{n.label.length > 18 ? n.label.slice(0, 17) + "…" : n.label}</text>
              <text x={p.x} y={p.y + 12} textAnchor="middle" fontSize="9" fontFamily="IBM Plex Mono, monospace"
                fill={st.text} opacity="0.7">{n.kind}</text>
            </g>
          );
        })}
      </svg>
      <div className="legend">
        <span><i style={{ background: "#1a2342" }} />focal pattern</span>
        <span><i style={{ background: "#ece8f7", border: "1px solid #7d6fb0" }} />linked resource</span>
        <span><i style={{ background: "#e7f0e9", border: "1px solid #3f6b46" }} />ontology class</span>
        <span style={{ color: "#3f6b46" }}>⁺ inferred by reasoner</span>
      </div>
    </div>
  );
}
