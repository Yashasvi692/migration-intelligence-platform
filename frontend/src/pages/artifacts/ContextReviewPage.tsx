import { useNavigate } from 'react-router-dom';

const techs = [
  { name: 'Java', version: '8', confidence: 'high', count: 24 },
  { name: 'Spring Boot', version: '2.3', confidence: 'high', count: 12 },
  { name: 'Maven', version: '3.6', confidence: 'medium', count: 1 },
  { name: 'Hibernate', version: '5.4', confidence: 'medium', count: 8 },
  { name: 'JUnit', version: '4.13', confidence: 'high', count: 6 },
];

export default function ContextReviewPage() {
  const navigate = useNavigate();

  return (
    <div className="context-review-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects')}
            aria-label="Back to projects"
          >
            &larr; Back
          </button>
          <h2>Context Review</h2>
        </div>
      </header>

      <div className="overview-card">
        <h3>Extracted Technologies</h3>
        <table className="tech-table">
          <thead>
            <tr>
              <th scope="col">Technology</th>
              <th scope="col">Version</th>
              <th scope="col">Confidence</th>
              <th scope="col">Occurrences</th>
            </tr>
          </thead>
          <tbody>
            {techs.map((t) => (
              <tr key={t.name}>
                <td>{t.name}</td>
                <td>{t.version}</td>
                <td>
                  <span className={`conf-badge conf-${t.confidence}`}>{t.confidence}</span>
                </td>
                <td>{t.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
