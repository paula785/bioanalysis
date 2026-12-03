import { useEffect, useMemo, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import {
  BookOpen,
  Check,
  Copy,
  Download,
  Maximize2,
  MessageSquare,
  Minimize2,
  Send,
  Sparkles,
  Square,
  Trash2,
  X,
} from 'lucide-react';
import { api, ApiFailure } from '../api/client';
import { ChatMarkdown } from '../components/ChatMarkdown';
import { download, type Schema } from '../domain';
import { useStudio, type ChatUiMessage } from '../state';
import { buildChatContext, formatChatTranscript, getStarterPrompts } from './chatContext';
import styles from './AiChat.module.css';

function newId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
}

export function AiChat() {
  const {
    drafts,
    runs,
    resolved,
    explorer,
    chatMessages,
    setChatMessages,
    chatOpen,
    setChatOpen,
    chatIncludeContext,
    setChatIncludeContext,
    clearChat,
  } = useStudio();
  const { pathname } = useLocation();

  const [input, setInput] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [statusInfo, setStatusInfo] = useState<Schema['ChatStatusResponse'] | null>(null);
  const [statusError, setStatusError] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const launcherRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const studioSnapshot = useMemo(
    () => ({ drafts, runs, resolved, explorer }),
    [drafts, runs, resolved, explorer],
  );
  const { context, badgeLabel } = useMemo(
    () => buildChatContext(pathname, studioSnapshot),
    [pathname, studioSnapshot],
  );
  const starterPrompts = useMemo(
    () => getStarterPrompts(pathname, studioSnapshot),
    [pathname, studioSnapshot],
  );

  useEffect(() => {
    if (!chatOpen) return;
    let active = true;
    void api
      .chatStatus()
      .then((res) => {
        if (active) {
          setStatusInfo(res);
          setStatusError('');
        }
      })
      .catch((err) => {
        if (active) {
          setStatusError(err instanceof Error ? err.message : 'Unable to reach AI chat service.');
        }
      });
    return () => {
      active = false;
    };
  }, [chatOpen]);

  useEffect(() => {
    if (chatOpen) {
      inputRef.current?.focus();
    }
  }, [chatOpen]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [chatMessages, chatOpen]);

  useEffect(() => {
    if (!chatOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setChatOpen(false);
        launcherRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [chatOpen, setChatOpen]);

  function stopStreaming() {
    abortRef.current?.abort();
  }

  async function sendMessage(rawText?: string) {
    const text = (rawText ?? input).trim();
    if (!text || streaming) return;

    const userMsg: ChatUiMessage = {
      id: newId(),
      role: 'user',
      content: text,
      createdAt: new Date().toISOString(),
    };
    const assistantId = newId();
    const assistantPlaceholder: ChatUiMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      createdAt: new Date().toISOString(),
      streaming: true,
    };

    const historyForApi: Schema['ChatMessage'][] = [
      ...chatMessages
        .filter((m) => !m.error && m.content.trim())
        .slice(-15)
        .map((m) => ({ role: m.role, content: m.content })),
      { role: 'user', content: text },
    ];

    setInput('');
    setChatMessages((prev) => [...prev, userMsg, assistantPlaceholder]);
    setStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await api.chatStream(
        {
          messages: historyForApi,
          include_context: chatIncludeContext,
          context: chatIncludeContext ? context : undefined,
        },
        {
          onMeta: (meta) => {
            setChatMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? {
                      ...m,
                      model: meta.model,
                      citations: meta.citations,
                      usedContext: meta.used_context,
                    }
                  : m,
              ),
            );
          },
          onDelta: (delta) => {
            setChatMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + delta } : m)),
            );
          },
          onDone: () => {
            setChatMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, streaming: false } : m)),
            );
          },
        },
        controller.signal,
      );
      setChatMessages((prev) =>
        prev.map((m) => (m.id === assistantId ? { ...m, streaming: false } : m)),
      );
    } catch (error) {
      if (
        controller.signal.aborted ||
        (error instanceof DOMException && error.name === 'AbortError')
      ) {
        setChatMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? {
                  ...m,
                  streaming: false,
                  content: m.content || 'Generation stopped.',
                }
              : m,
          ),
        );
      } else {
        const message =
          error instanceof ApiFailure
            ? error.message
            : error instanceof Error
              ? error.message
              : 'Unable to complete AI response.';
        setChatMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, streaming: false, error: message, content: m.content }
              : m,
          ),
        );
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
      }
      setStreaming(false);
    }
  }

  function copyMessage(id: string, content: string) {
    void navigator.clipboard
      ?.writeText(content)
      .then(() => {
        setCopiedId(id);
        setTimeout(() => setCopiedId((curr) => (curr === id ? null : curr)), 1600);
      })
      .catch(() => {});
  }

  return (
    <div className={styles.wrapper}>
      {chatOpen && (
        <section
          id="genomelens-ai-chat"
          role="dialog"
          aria-label="GenomeLens AI Research Assistant"
          className={`${styles.panel} ${expanded ? styles.expanded : ''}`}
        >
          <header className={styles.header}>
            <div className={styles.titleBlock}>
              <span className={styles.titleIcon} aria-hidden="true">
                <Sparkles size={16} />
              </span>
              <div>
                <h2 className={styles.title}>GenomeLens AI</h2>
                <p className={styles.subtitle}>
                  {statusInfo
                    ? `${statusInfo.model} · ${statusInfo.rag_documents} RAG docs`
                    : 'Genomics RAG assistant'}
                </p>
              </div>
            </div>
            <div className={styles.headerActions}>
              <button
                type="button"
                className="icon-button"
                aria-label={expanded ? 'Compact chat width' : 'Expand chat width'}
                title={expanded ? 'Compact width' : 'Expand width'}
                onClick={() => setExpanded((prev) => !prev)}
              >
                {expanded ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
              </button>
              <button
                type="button"
                className="icon-button"
                aria-label="Export chat transcript"
                title="Export chat as Markdown"
                disabled={chatMessages.length === 0}
                onClick={() =>
                  download(
                    'genomelens-ai-chat.md',
                    formatChatTranscript(chatMessages),
                    'text/markdown',
                  )
                }
              >
                <Download size={15} />
              </button>
              <button
                type="button"
                className="icon-button"
                aria-label="Clear chat"
                title="Clear conversation"
                disabled={chatMessages.length === 0 || streaming}
                onClick={clearChat}
              >
                <Trash2 size={15} />
              </button>
              <button
                type="button"
                className="icon-button"
                aria-label="Close AI chat"
                title="Close (Esc)"
                onClick={() => {
                  setChatOpen(false);
                  launcherRef.current?.focus();
                }}
              >
                <X size={16} />
              </button>
            </div>
          </header>

          <div className={styles.contextBar}>
            <label className={styles.contextToggle}>
              <input
                type="checkbox"
                checked={chatIncludeContext}
                onChange={(e) => setChatIncludeContext(e.target.checked)}
              />
              <span>Include active analysis</span>
            </label>
            <span className={styles.contextBadge} title={badgeLabel}>
              {chatIncludeContext ? badgeLabel : 'Context off · standalone'}
            </span>
          </div>

          {statusInfo && !statusInfo.configured && (
            <div className={styles.statusNotice} role="alert">
              {statusInfo.message}
            </div>
          )}
          {statusError && (
            <div className={styles.statusNotice} role="alert">
              {statusError}
            </div>
          )}

          <div className={styles.messages} role="log" aria-live="polite" aria-label="Chat messages">
            {chatMessages.length === 0 ? (
              <div className={styles.emptyState}>
                <p className={styles.emptyIntro}>
                  Ask about DNA regulatory motifs, variant consequences, AMR mechanisms, VCF fields,
                  or your active GenomeLens results. Answers cite local curated genomics references.
                </p>
                <div className={styles.starterGroup}>
                  <span className={styles.starterLabel}>Suggested prompts</span>
                  {starterPrompts.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      className={styles.starterChip}
                      onClick={() => void sendMessage(prompt)}
                      disabled={streaming}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              chatMessages.map((msg) => (
                <article
                  key={msg.id}
                  className={`${styles.message} ${
                    msg.role === 'user' ? styles.userMessage : styles.assistantMessage
                  }`}
                >
                  <div className={styles.messageMeta}>
                    <span>{msg.role === 'user' ? 'You' : 'GenomeLens AI'}</span>
                    {msg.role === 'assistant' && msg.content && !msg.streaming && (
                      <button
                        type="button"
                        className={styles.msgCopyBtn}
                        aria-label="Copy response"
                        onClick={() => copyMessage(msg.id, msg.content)}
                      >
                        {copiedId === msg.id ? <Check size={12} /> : <Copy size={12} />}
                        {copiedId === msg.id ? 'Copied' : 'Copy'}
                      </button>
                    )}
                  </div>

                  {msg.role === 'user' ? (
                    <p className={styles.userText}>{msg.content}</p>
                  ) : (
                    <>
                      {msg.content ? (
                        <ChatMarkdown content={msg.content} />
                      ) : msg.streaming ? (
                        <div className={styles.typingDots} aria-label="Generating response">
                          <span />
                          <span />
                          <span />
                        </div>
                      ) : null}
                      {msg.streaming && msg.content && (
                        <span className={styles.streamCursor} aria-hidden="true" />
                      )}
                      {msg.error && (
                        <div className={styles.msgError} role="alert">
                          {msg.error}
                        </div>
                      )}
                      {msg.citations && msg.citations.length > 0 && (
                        <details className={styles.citations}>
                          <summary>
                            <BookOpen size={13} aria-hidden="true" />
                            Sources ({msg.citations.length})
                          </summary>
                          <ul className={styles.citationList}>
                            {msg.citations.map((cit, idx) => (
                              <li key={cit.id} className={styles.citationItem}>
                                <div className={styles.citationHead}>
                                  <span className={styles.citationIndex}>[{idx + 1}]</span>
                                  <strong>{cit.title}</strong>
                                  <span className={styles.citationCat}>{cit.category}</span>
                                </div>
                                <div className={styles.citationSource}>{cit.source}</div>
                                <p className={styles.citationSnippet}>{cit.snippet}</p>
                              </li>
                            ))}
                          </ul>
                        </details>
                      )}
                    </>
                  )}
                </article>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          <form
            className={styles.composer}
            onSubmit={(event) => {
              event.preventDefault();
              void sendMessage();
            }}
          >
            <label htmlFor="ai-chat-input" className="sr-only">
              Ask the GenomeLens AI Research Assistant
            </label>
            <textarea
              ref={inputRef}
              id="ai-chat-input"
              className={styles.textarea}
              rows={2}
              value={input}
              placeholder="Ask about sequences, motifs, variants, AMR, or your results…"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  void sendMessage();
                }
              }}
            />
            {streaming ? (
              <button
                type="button"
                className={`button secondary ${styles.sendBtn}`}
                onClick={stopStreaming}
                aria-label="Stop generating"
              >
                <Square size={14} /> Stop
              </button>
            ) : (
              <button
                type="submit"
                className={`button primary ${styles.sendBtn}`}
                disabled={!input.trim()}
                aria-label="Send message"
              >
                <Send size={14} /> Send
              </button>
            )}
          </form>
          <div className={styles.disclaimer}>
            Exploratory research assistant · Session memory only · Not for clinical diagnosis
          </div>
        </section>
      )}

      <button
        ref={launcherRef}
        type="button"
        className={styles.launcher}
        aria-label={chatOpen ? 'Close GenomeLens AI Assistant' : 'Open GenomeLens AI Assistant'}
        aria-expanded={chatOpen}
        aria-controls="genomelens-ai-chat"
        onClick={() => setChatOpen((prev) => !prev)}
      >
        <MessageSquare size={18} aria-hidden="true" />
        <span className={styles.launcherLabel}>AI Assistant</span>
        {chatMessages.length > 0 && !chatOpen && (
          <span className={styles.launcherCount}>{chatMessages.length}</span>
        )}
      </button>
    </div>
  );
}
