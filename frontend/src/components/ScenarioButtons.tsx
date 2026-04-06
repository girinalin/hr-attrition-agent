type Props = {
  selectedEmployeeId: string;
  onSelect: (prompt: string) => void;
  onSelectStreaming: (prompt: string) => void;
  disabled: boolean;
};

const SCENARIOS = [
  {
    label: "1. Employee Risk Review",
    icon: "🔍",
    streaming: false,
    prompt: (id: string) =>
      `What is the attrition risk for employee ${id}? Give me their full profile, ML risk score, sentiment, and recommendations.`,
  },
  {
    label: "2. Department Hotspot",
    icon: "🏢",
    streaming: false,
    prompt: () => "Which department has the highest attrition risk this quarter? Compare all departments.",
  },
  {
    label: "3. Retention Planning",
    icon: "📋",
    streaming: false,
    prompt: (id: string) => `What retention actions should I take for ${id} this week?`,
  },
  {
    label: "4. Memory Continuity",
    icon: "🧠",
    streaming: false,
    prompt: (id: string) => `What interventions have we discussed in previous sessions for ${id}?`,
  },
  {
    label: "5. Policy Lookup",
    icon: "📖",
    streaming: false,
    prompt: () => "What is our policy on counter-offers? What are the approval limits by job level?",
  },
  {
    label: "6. Live Analytics",
    icon: "⚙️",
    streaming: true,
    prompt: (id: string) =>
      `Run a live attrition analysis across all departments. Include attrition rates by department, ` +
      `age band, overtime status, and salary quartile. Use the code interpreter for the computation. ` +
      `Employee context: ${id}.`,
  },
];

export default function ScenarioButtons({ selectedEmployeeId, onSelect, onSelectStreaming, disabled }: Props) {
  return (
    <div className="scenario-buttons">
      <h3>Demo Scenarios</h3>
      {SCENARIOS.map((s) => (
        <button
          key={s.label}
          className={`scenario-chip ${s.streaming ? 'scenario-chip--streaming' : ''}`}
          disabled={disabled}
          onClick={() => {
            const prompt = s.prompt(selectedEmployeeId);
            s.streaming ? onSelectStreaming(prompt) : onSelect(prompt);
          }}
        >
          <span className="scenario-icon">{s.icon}</span>
          <span>{s.label}</span>
          {s.streaming && <span className="scenario-live-badge">LIVE</span>}
        </button>
      ))}
    </div>
  );
}
