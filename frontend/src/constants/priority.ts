export const PRIORITY_VALUES = {
  LOW: 25,
  MEDIUM: 50,
  HIGH: 75,
  CRITICAL: 100,
} as const;

export type PriorityLabel = keyof typeof PRIORITY_VALUES;

const LABEL_BY_VALUE: Record<number, PriorityLabel> = {};
for (const [label, value] of Object.entries(PRIORITY_VALUES)) {
  LABEL_BY_VALUE[value] = label as PriorityLabel;
}

export function priorityLabelToValue(label: PriorityLabel): number {
  return PRIORITY_VALUES[label];
}

export function priorityValueToLabel(value: number | null | undefined): string {
  if (value == null) return 'None';
  return LABEL_BY_VALUE[value] ?? `Unknown (${value})`;
}
