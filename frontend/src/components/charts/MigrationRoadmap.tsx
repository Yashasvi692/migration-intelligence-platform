import { MigrationPhase } from './architecture';

interface MigrationRoadmapProps {
  phases: MigrationPhase[];
  title?: string;
}

export function MigrationRoadmap({ phases, title }: MigrationRoadmapProps) {
  return (
    <div className="migration-roadmap" role="figure" aria-label={title ?? 'Migration roadmap'}>
      {title && <h4 className="chart-title">{title}</h4>}
      <div className="roadmap-phases">
        {phases.map((phase, i) => (
          <div key={phase.name} className="roadmap-phase">
            <div className="roadmap-phase-header">
              <span className="roadmap-phase-number">Phase {i + 1}</span>
              <span className="roadmap-phase-name">{phase.name}</span>
            </div>
            <p className="roadmap-phase-desc">{phase.description}</p>
            {phase.technologies.length > 0 && (
              <div className="roadmap-mappings">
                {phase.technologies.map((t, j) => (
                  <div key={j} className="roadmap-mapping">
                    <span className="roadmap-from">{t.from}</span>
                    <span className="roadmap-arrow" aria-hidden="true">
                      &rarr;
                    </span>
                    <span className="roadmap-to">{t.to}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
