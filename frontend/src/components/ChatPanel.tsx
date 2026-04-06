import { FormEvent, useState } from 'react';
import type { Message } from '../App';

type ChatPanelProps = {
  messages: Message[];
  onSend: (text: string) => void;
  loading: boolean;
};

function ChatPanel({ messages, onSend, loading }: ChatPanelProps) {
  const [input, setInput] = useState('');

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!input.trim()) return;
    onSend(input.trim());
    setInput('');
  };

  return (
    <div className="chat-panel">
      <div className="message-list">
        {messages.map((message) => (
          <div key={message.id} className={`message-item ${message.sender}`}>
            <div className={`message-bubble ${message.streaming ? 'streaming' : ''}`}>
              <strong>{message.sender}</strong>

              {/* Tool activity status line — shown while a tool is running */}
              {message.toolActivity && (
                <p className="tool-activity">{message.toolActivity}</p>
              )}

              {/* Message text — pre-wrap to preserve code interpreter output formatting */}
              <p className="message-text" style={{ whiteSpace: 'pre-wrap' }}>
                {message.text}
                {message.streaming && <span className="typing-cursor" />}
              </p>
            </div>
          </div>
        ))}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <textarea
          className="chat-input"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={loading ? 'Waiting for agent...' : 'Ask the HR strategist a question...'}
          disabled={loading}
        />
        <button className="chat-button" type="submit" disabled={loading || !input.trim()}>
          {loading ? 'Thinking…' : 'Send'}
        </button>
      </form>
    </div>
  );
}

export default ChatPanel;
