import { useState } from 'react';

interface ReviewStep {
  id: string;
  name: string;
  status: 'pending' | 'approved' | 'rejected';
  reviewer?: string;
}

interface ReviewWorkflowProps {
  steps?: ReviewStep[];
}

export function ReviewWorkflow({ steps = [] }: ReviewWorkflowProps) {
  const [localSteps] = useState<ReviewStep[]>(
    steps.length > 0
      ? steps
      : [
          { id: '1', name: 'Architecture Review', status: 'approved', reviewer: 'Alice' },
          { id: '2', name: 'Security Review', status: 'pending' },
          { id: '3', name: 'Stakeholder Approval', status: 'pending' },
        ]
  );

  return (
    <div className="review-workflow">
      <h3>Review Workflow</h3>
      <div className="review-steps">
        {localSteps.map((s) => (
          <div key={s.id} className={`review-step step-${s.status}`}>
            <div className="step-icon">
              {s.status === 'approved' ? '\u2713' : s.status === 'rejected' ? '\u2717' : '\u25CB'}
            </div>
            <div className="step-info">
              <span className="step-name">{s.name}</span>
              {s.reviewer && <span className="step-reviewer">by {s.reviewer}</span>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
