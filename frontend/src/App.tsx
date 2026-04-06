import { useState, useRef, useEffect } from 'react';
import ChatPanel from './components/ChatPanel';
import EmployeeSidebar from './components/EmployeeSidebar';
import ScenarioButtons from './components/ScenarioButtons';

export type Message = {
  id: string;
  sender: 'HR' | 'Agent' | 'System';
  text: string;
  streaming?: boolean;       // true while tokens are still arriving
  toolActivity?: string;     // current tool being called, shown as status line
};

const EMPLOYEES = [
  { id: 'EMP0001', name: 'Aisha Patel',  role: 'Product Manager',   location: 'Seattle'  },
  { id: 'EMP0024', name: 'Marcus Lee',   role: 'Data Analyst',       location: 'Austin'   },
  { id: 'EMP0108', name: 'Sofia Chen',   role: 'Engineering Lead',   location: 'New York' },
];

const WELCOME: Message = {
  id: 'welcome',
  sender: 'System',
  text: 'Welcome to the HR Attrition Strategist. Select an employee from the sidebar and ask a question, or click a scenario below.',
};

function newId() { return crypto.randomUUID(); }

const TOOL_LABELS: Record<string, string> = {
  get_employee_profile:      '🔍 Fetching employee profile…',
  list_high_risk_employees:  '📊 Loading high-risk employees…',
  get_department_summary:    '🏢 Summarising department data…',
  analyze_attrition_risk:    '🤖 Running ML risk model…',
  get_employee_sentiment:    '💬 Analysing sentiment…',
  search_hr_policies:        '📖 Searching HR policy manual…',
  recall_previous_sessions:  '🧠 Recalling previous sessions…',
  save_intervention:         '💾 Saving intervention note…',
  store_analysis_report:     '📁 Storing analysis report…',
  code_interpreter:          '⚙️ Running Python analysis…',
  execute_python:            '⚙️ Running Python analysis…',
};

export default function App() {
  const [messages, setMessages]   = useState<Message[]>([WELCOME]);
  const [selected, setSelected]   = useState(EMPLOYEES[0]);
  const [loading, setLoading]     = useState(false);
  const [conversationId]          = useState(newId());
  const bottomRef                 = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addMessage = (sender: Message['sender'], text: string, extra?: Partial<Message>) => {
    const msg: Message = { id: newId(), sender, text, ...extra };
    setMessages(prev => [...prev, msg]);
    return msg.id;
  };

  const updateMessage = (id: string, patch: Partial<Message>) => {
    setMessages(prev => prev.map(m => m.id === id ? { ...m, ...patch } : m));
  };

  // Standard (non-streaming) send
  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return;
    addMessage('HR', text);
    setLoading(true);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: `Employee context: ${selected.id} (${selected.name}, ${selected.role}). Question: ${text}`,
          conversation_id: conversationId,
          user_id: 'hr-manager',
        }),
      });
      const data = await res.json();
      addMessage('Agent', data?.response || 'No response received.');
    } catch {
      addMessage('Agent', '❌ Unable to reach the agent. Please check the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  // Streaming send — used for Scenario 6 (Live Analytics)
  const sendStreamingMessage = async (text: string) => {
    if (!text.trim() || loading) return;
    addMessage('HR', text);
    setLoading(true);

    // Create a placeholder agent bubble that we'll update token-by-token
    const agentMsgId = addMessage('Agent', '', { streaming: true });

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: `Employee context: ${selected.id} (${selected.name}, ${selected.role}). Question: ${text}`,
          conversation_id: conversationId,
          user_id: 'hr-manager',
          streaming: true,
        }),
      });

      if (!res.body) throw new Error('No response body');

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const raw = decoder.decode(value, { stream: true });
        // SSE lines look like: "data: {...}\n\n"
        for (const line of raw.split('\n')) {
          if (!line.startsWith('data: ')) continue;
          try {
            const chunk = JSON.parse(line.slice(6));

            if (chunk.type === 'token') {
              accumulated += chunk.text;
              updateMessage(agentMsgId, { text: accumulated, toolActivity: undefined });
            } else if (chunk.type === 'tool_start') {
              updateMessage(agentMsgId, {
                toolActivity: TOOL_LABELS[chunk.tool] ?? `⚙️ Calling ${chunk.tool}…`,
              });
            } else if (chunk.type === 'tool_end') {
              updateMessage(agentMsgId, { toolActivity: undefined });
            } else if (chunk.type === 'done') {
              updateMessage(agentMsgId, { streaming: false, toolActivity: undefined });
            } else if (chunk.type === 'error') {
              updateMessage(agentMsgId, {
                text: `❌ ${chunk.text}`, streaming: false, toolActivity: undefined,
              });
            }
          } catch {
            // malformed SSE line — skip
          }
        }
      }

      // Ensure streaming flag is cleared even if 'done' event was missed
      updateMessage(agentMsgId, { streaming: false, toolActivity: undefined });
    } catch (err) {
      updateMessage(agentMsgId, {
        text: '❌ Streaming failed. Please check the backend is running.',
        streaming: false,
        toolActivity: undefined,
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h2>Employees</h2>
        <EmployeeSidebar
          employees={EMPLOYEES}
          selectedId={selected.id}
          onSelect={setSelected}
        />
        <ScenarioButtons
          selectedEmployeeId={selected.id}
          onSelect={sendMessage}
          onSelectStreaming={sendStreamingMessage}
          disabled={loading}
        />
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <h1>HR Attrition Strategist</h1>
            <p>Powered by AWS Bedrock AgentCore · LangGraph · Amazon Nova</p>
          </div>
          <div className="employee-chip">
            <span>{selected.name}</span>
            <small>{selected.role} · {selected.location}</small>
          </div>
        </header>

        <ChatPanel messages={messages} onSend={sendMessage} loading={loading} />
        <div ref={bottomRef} />
      </main>
    </div>
  );
}
