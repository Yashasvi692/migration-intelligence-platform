export const statusLabels: Record<string, string> = {
  CREATED: 'Created',
  CONFIGURING: 'Configuring',
  ANALYZED: 'Analyzed',
  ANALYZING: 'Analyzing',
  REVIEWING: 'Reviewing',
  COMPLETED: 'Completed',
  ARCHIVED: 'Archived',
};

export const statusOrder = ['CREATED', 'CONFIGURING', 'ANALYZING', 'REVIEWING', 'COMPLETED'];

export function isStepCompleted(currentStatus: string, step: string): boolean {
  return statusOrder.indexOf(currentStatus) > statusOrder.indexOf(step);
}
