interface PersonaSwitcherProps {
  value: string;
  onChange: (v: string) => void;
}

const personas = [
  { id: 'executive', label: 'Executive' },
  { id: 'architect', label: 'Architect' },
  { id: 'developer', label: 'Developer' },
  { id: 'manager', label: 'Project Manager' },
];

export function PersonaSwitcher({ value, onChange }: PersonaSwitcherProps) {
  return (
    <div className="persona-switcher">
      <label htmlFor="persona-select">View as:</label>
      <select id="persona-select" value={value} onChange={(e) => onChange(e.target.value)}>
        {personas.map((p) => (
          <option key={p.id} value={p.id}>
            {p.label}
          </option>
        ))}
      </select>
    </div>
  );
}
