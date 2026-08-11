interface Citation {
  source: string;
  title: string;
}

interface CitationViewerProps {
  citations: Citation[];
}

export function CitationViewer({ citations }: CitationViewerProps) {
  return (
    <section className="citation-viewer" aria-label="Sources">
      <h4>Sources</h4>
      <ul>
        {citations.map((c, i) => (
          <li key={i}>
            <strong>{c.source}</strong>: {c.title}
          </li>
        ))}
      </ul>
    </section>
  );
}
