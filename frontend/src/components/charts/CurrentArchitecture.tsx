import { ArchitectureNode, ArchitectureEdge } from './architecture';

interface CurrentArchitectureProps {
  nodes: ArchitectureNode[];
  edges: ArchitectureEdge[];
  title?: string;
}

const LAYER_ORDER = ['infrastructure', 'data', 'application', 'presentation'];
const NODE_W = 140;
const NODE_H = 36;
const LAYER_GAP = 40;
const NODE_GAP = 20;
const PADDING = 40;
const SVG_W = 600;

function layoutNodes(nodes: ArchitectureNode[]): Map<string, { x: number; y: number }> {
  const byLayer = new Map<string, ArchitectureNode[]>();
  for (const n of nodes) {
    const layer = n.layer ?? 'application';
    if (!byLayer.has(layer)) byLayer.set(layer, []);
    byLayer.get(layer)!.push(n);
  }
  const positions = new Map<string, { x: number; y: number }>();
  let y = PADDING;
  for (const layer of LAYER_ORDER) {
    const layerNodes = byLayer.get(layer);
    if (!layerNodes) continue;
    const totalW = layerNodes.length * NODE_W + (layerNodes.length - 1) * NODE_GAP;
    let x = (SVG_W - totalW) / 2;
    for (const n of layerNodes) {
      positions.set(n.id, { x, y });
      x += NODE_W + NODE_GAP;
    }
    y += NODE_H + LAYER_GAP;
  }
  return positions;
}

function svgH(nodes: ArchitectureNode[]): number {
  const layers = new Set(nodes.map((n) => n.layer ?? 'application'));
  return layers.size * (NODE_H + LAYER_GAP) + PADDING * 2 - LAYER_GAP;
}

export function CurrentArchitecture({ nodes, edges, title }: CurrentArchitectureProps) {
  const positions = layoutNodes(nodes);
  const height = Math.max(svgH(nodes), 200);
  return (
    <div
      className="architecture-diagram"
      role="figure"
      aria-label={title ?? 'Current architecture diagram'}
    >
      {title && <h4 className="chart-title">{title}</h4>}
      <svg
        viewBox={`0 0 ${SVG_W} ${height}`}
        className="arch-svg"
        role="img"
        aria-label="Current architecture showing existing technologies and dependencies"
      >
        {edges.map((e, i) => {
          const from = positions.get(e.from);
          const to = positions.get(e.to);
          if (!from || !to) return null;
          return (
            <g key={i}>
              <line
                x1={from.x + NODE_W / 2}
                y1={from.y + NODE_H / 2}
                x2={to.x + NODE_W / 2}
                y2={to.y + NODE_H / 2}
                className="arch-edge"
              />
              {e.label && (
                <text
                  x={(from.x + to.x + NODE_W) / 2}
                  y={(from.y + to.y + NODE_H) / 2 - 4}
                  className="arch-edge-label"
                  textAnchor="middle"
                >
                  {e.label}
                </text>
              )}
            </g>
          );
        })}
        {nodes.map((n) => {
          const pos = positions.get(n.id);
          if (!pos) return null;
          const isRetired = n.status === 'retired';
          return (
            <g key={n.id}>
              <rect
                x={pos.x}
                y={pos.y}
                width={NODE_W}
                height={NODE_H}
                rx={6}
                className={`arch-node arch-node-${n.status ?? 'current'}`}
              />
              <title>
                {n.label}
                {isRetired ? ' (retired)' : ''}
              </title>
              <text
                x={pos.x + NODE_W / 2}
                y={pos.y + NODE_H / 2 + 1}
                className="arch-node-label"
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {n.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
