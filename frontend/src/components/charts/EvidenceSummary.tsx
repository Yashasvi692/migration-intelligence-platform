export interface EvidenceItem {
  category: string;
  count: number;
  status: 'verified' | 'pending' | 'contested';
}

interface EvidenceSummaryProps {
  items: EvidenceItem[];
  total?: number;
  title?: string;
}

export function EvidenceSummary({ items, total, title }: EvidenceSummaryProps) {
  const totalCount = total ?? items.reduce((s, i) => s + i.count, 0);
  return (
    <div className="evidence-summary" role="figure" aria-label={title ?? 'Evidence summary'}>
      {title && <h4 className="chart-title">{title}</h4>}
      <div className="evidence-total">{totalCount} total evidence items</div>
      {items.length > 0 && (
        <table className="evidence-table">
          <thead>
            <tr>
              <th scope="col">Category</th>
              <th scope="col">Count</th>
              <th scope="col">Status</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.category}>
                <td>{item.category}</td>
                <td>{item.count}</td>
                <td>
                  <span className={`evidence-status evidence-${item.status}`}>{item.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
