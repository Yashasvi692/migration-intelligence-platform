export interface ArchitectureNode {
  id: string;
  label: string;
  layer?: string;
  status?: 'current' | 'target' | 'retained' | 'retired';
}

export interface ArchitectureEdge {
  from: string;
  to: string;
  label?: string;
}

export interface MigrationPhase {
  name: string;
  description: string;
  technologies: { from: string; to: string }[];
}
