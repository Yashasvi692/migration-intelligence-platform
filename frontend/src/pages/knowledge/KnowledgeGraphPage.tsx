import { useNavigate } from 'react-router-dom';
import { useProject } from '../../context/ProjectContext';

const nodes = [
  { id: '1', label: 'Java 8', group: 'source' },
  { id: '2', label: 'Java 17', group: 'target' },
  { id: '3', label: 'Spring Boot 2.3', group: 'current' },
  { id: '4', label: 'Spring Boot 3.x', group: 'target' },
  { id: '5', label: 'Jakarta EE', group: 'related' },
];

const edges = [
  { from: '1', to: '2', label: 'upgrade' },
  { from: '3', to: '4', label: 'upgrade' },
  { from: '1', to: '3', label: 'depends' },
  { from: '2', to: '4', label: 'compatible' },
  { from: '2', to: '5', label: 'migrate' },
];

const positions: Record<string, [number, number]> = {
  '1': [100, 200],
  '2': [500, 200],
  '3': [200, 80],
  '4': [400, 80],
  '5': [500, 320],
};

function nodeX(id: string) {
  return positions[id]?.[0] ?? 300;
}
function nodeY(id: string) {
  return positions[id]?.[1] ?? 200;
}

export default function KnowledgeGraphPage() {
  const navigate = useNavigate();
  const { projectId } = useProject();

  return (
    <div className="knowledge-graph-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects/' + projectId + '/knowledge')}
            aria-label="Back to knowledge"
          >
            &larr; Back
          </button>
          <h2>Knowledge Graph</h2>
        </div>
      </header>

      <div className="graph-container">
        <svg
          viewBox="0 0 600 400"
          className="graph-svg"
          role="img"
          aria-label="Knowledge graph showing technology relationships and migration paths"
        >
          {edges.map((e, i) => {
            const from = nodes.find((n) => n.id === e.from)!;
            const to = nodes.find((n) => n.id === e.to)!;
            const fx = nodeX(from.id);
            const fy = nodeY(from.id);
            const tx = nodeX(to.id);
            const ty = nodeY(to.id);
            return (
              <g key={i}>
                <line x1={fx} y1={fy} x2={tx} y2={ty} className="graph-edge" />
                <text
                  x={(fx + tx) / 2}
                  y={(fy + ty) / 2 - 6}
                  className="graph-edge-label"
                  textAnchor="middle"
                >
                  {e.label}
                </text>
              </g>
            );
          })}
          {nodes.map((n) => (
            <g key={n.id}>
              <title>{n.label}</title>
              <circle
                cx={nodeX(n.id)}
                cy={nodeY(n.id)}
                r={28}
                className={`graph-node graph-node-${n.group}`}
              />
              <text
                x={nodeX(n.id)}
                y={nodeY(n.id) + 1}
                className="graph-node-label"
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {n.label}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
}
