export interface TraceLink {
  from: string;
  fromType: 'finding' | 'recommendation';
  to: string;
  toType: 'evidence' | 'knowledge' | 'source';
}

interface TraceabilityDiagramProps {
  links: TraceLink[];
  title?: string;
}

export function TraceabilityDiagram({ links, title }: TraceabilityDiagramProps) {
  return (
    <div
      className="traceability-diagram"
      role="figure"
      aria-label={title ?? 'Traceability diagram'}
    >
      {title && <h4 className="chart-title">{title}</h4>}
      {links.length === 0 && <p className="empty-state">No traceability links available.</p>}
      {links.length > 0 && (
        <table className="trace-table">
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Type</th>
              <th scope="col" aria-label="traces to">
                &rarr;
              </th>
              <th scope="col">Target</th>
              <th scope="col">Target Type</th>
            </tr>
          </thead>
          <tbody>
            {links.map((link, i) => (
              <tr key={i}>
                <td className="trace-from">{link.from}</td>
                <td>
                  <span className={`trace-badge trace-${link.fromType}`}>{link.fromType}</span>
                </td>
                <td className="trace-arrow" aria-hidden="true">
                  &rarr;
                </td>
                <td className="trace-to">{link.to}</td>
                <td>
                  <span className={`trace-badge trace-${link.toType}`}>{link.toType}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
