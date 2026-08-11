import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useProject } from '../../context/ProjectContext';
import { useProjectContext } from '../../hooks/useProjectContext';
import { PersonaSwitcher } from '../../components/PersonaSwitcher';
import { ErrorMessage } from '../../components/ErrorMessage';
import { MarkdownMessage } from '../../components/MarkdownMessage';
import { conversationService } from '../../services/conversationService';
import {
  buildContextAwareGreeting,
  buildContextAwarePrompts,
} from '../../services/contextAssembly';

interface Citation {
  source: string;
  title: string;
  citation_id?: string;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
}

export default function AIAssistantPage() {
  const { projectId, project } = useProject();
  const { context: contextData, loading: contextLoading } = useProjectContext();

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [persona, setPersona] = useState('architect');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initDone, setInitDone] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const greeting = useMemo(
    () => buildContextAwareGreeting(contextData, project),
    [contextData, project]
  );

  const scrollToBottom = useCallback(() => {
    if (typeof messagesEndRef.current?.scrollIntoView === 'function') {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading, scrollToBottom]);

  const initSession = useCallback(async () => {
    if (!projectId || !project || initDone || contextLoading) return;
    try {
      const session = await conversationService.createSession(projectId, persona);
      setSessionId(session.session_id);
      setMessages([{ id: 'init', role: 'assistant', content: greeting }]);
      setInitDone(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to create conversation');
    }
  }, [projectId, project, persona, initDone, contextLoading, greeting]);

  useEffect(() => {
    if (projectId && project && !contextLoading && !initDone) {
      initSession();
    }
  }, [projectId, project, contextLoading, initDone, initSession]);

  const handleSend = async () => {
    if (!input.trim() || !sessionId || !projectId) return;

    const userMsg: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);
    setError(null);

    try {
      const result = await conversationService.sendMessage(projectId, sessionId, input);
      const aiMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: result.assistant_message.content,
        citations:
          result.assistant_message.citations?.map((c) => ({
            source: (c as any).source_id ?? '',
            title: c.title,
            citation_id: (c as any).citation_id ?? undefined,
          })) ?? [],
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to send message');
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 2).toString(),
          role: 'assistant',
          content: 'Sorry, I encountered an error processing your request.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handlePrompt = (p: string) => {
    setInput(p);
  };

  const suggestedPrompts = useMemo(
    () => buildContextAwarePrompts(contextData, project),
    [contextData, project]
  );

  return (
    <div className="ai-assistant-page">
      <header className="page-header">
        <h2>AI Assistant</h2>
        <div className="page-header-actions">
          {project && <span className="knowledge-context-hint">{project.name}</span>}
          <PersonaSwitcher value={persona} onChange={setPersona} />
        </div>
      </header>

      {error && <ErrorMessage message={error} />}

      <div className="chat-container">
        <div className="chat-messages" role="log" aria-live="polite" aria-label="Chat messages">
          {messages.map((m) => (
            <div key={m.id} className={`chat-message chat-${m.role}`}>
              <div className="message-bubble">
                {m.role === 'user' ? m.content : <MarkdownMessage content={m.content} />}
              </div>
              {m.citations && m.citations.length > 0 && (
                <div className="message-citations">
                  {m.citations.map((c, i) => (
                    <span key={i} className="citation-chip" title={c.title}>
                      <span aria-hidden="true" className="citation-marker">
                        &#9632;
                      </span>
                      {c.citation_id || c.source || c.title}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="chat-message chat-assistant">
              <div className="message-bubble">
                <span className="typing-indicator" role="status" aria-label="Assistant is typing">
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                  <span className="typing-dot" />
                </span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="suggested-prompts">
          {suggestedPrompts.map((p) => (
            <button
              key={p}
              className={`prompt-chip${input === p ? ' selected' : ''}`}
              onClick={() => handlePrompt(p)}
              title={input === p ? 'Selected prompt' : undefined}
            >
              {p}
            </button>
          ))}
        </div>

        <div className="chat-input">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            placeholder="Ask about the migration analysis..."
            aria-label="Type your message"
            disabled={!sessionId}
          />
          <button className="btn btn-primary" onClick={handleSend} disabled={!sessionId || loading}>
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
