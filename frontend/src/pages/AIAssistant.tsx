import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  ChevronRight,
  CornerDownRight,
  ExternalLink,
  FileText,
  GitBranch,
  HelpCircle,
  Send,
  Sparkles,
} from 'lucide-react';
import { API_BASE_URL, refreshSessionOnce } from '../context/AuthContext';
import { type Citation } from '../types/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  confidence_score?: number;
  related_questions?: string[];
  isStreaming?: boolean;
}

export const AIAssistant: React.FC = () => {
  const location = useLocation();

  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content:
        'Hello! I am NexusQuery AI, your enterprise knowledge assistant. Ask questions across your indexed documents, Git repositories, and wikis.',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const handledQueryRef = useRef<string | null>(null);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = useCallback(
    async (textToSend: string) => {
      const queryText = textToSend.trim();
      if (!queryText) return;

      setInput('');
      setLoading(true);

      const userMsgId = `${Date.now()}-user`;
      const assistantMsgId = `${Date.now()}-assistant`;

      setMessages((prev) => [
        ...prev,
        { id: userMsgId, role: 'user', content: queryText },
        { id: assistantMsgId, role: 'assistant', content: '', isStreaming: true },
      ]);

      try {
        const sendStreamRequest = () =>
          fetch(`${API_BASE_URL}/api/chat/stream`, {
            method: 'POST',
            credentials: 'include',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query: queryText }),
          });

        let response = await sendStreamRequest();
        if (response.status === 401) {
          await refreshSessionOnce();
          response = await sendStreamRequest();
        }

        if (!response.ok) {
          throw new Error(`HTTP Error ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
          throw new Error('Response stream unavailable');
        }

        const decoder = new TextDecoder();
        let sseBuffer = '';
        let accumulatedAnswer = '';

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;

          sseBuffer += decoder.decode(value, { stream: true });
          const frames = sseBuffer.split('\n\n');
          sseBuffer = frames.pop() ?? '';

          for (const frame of frames) {
            for (const line of frame.split('\n')) {
              if (!line.startsWith('data: ')) continue;
              const parsed = JSON.parse(line.slice(6)) as {
                token?: string;
                done?: boolean;
                confidence_score?: number;
                citations?: Citation[];
                related_questions?: string[];
              };

              if (parsed.token) {
                accumulatedAnswer += parsed.token;
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === assistantMsgId ? { ...msg, content: accumulatedAnswer } : msg
                  )
                );
              }

              if (parsed.done) {
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === assistantMsgId
                      ? {
                        ...msg,
                        content: accumulatedAnswer.trim() || msg.content.trim(),
                        isStreaming: false,
                        confidence_score: parsed.confidence_score,
                        citations: parsed.citations,
                        related_questions: parsed.related_questions,
                      }
                      : msg
                  )
                );
              }
            }
          }
        }

        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMsgId && msg.isStreaming ? { ...msg, isStreaming: false } : msg
          )
        );
      } catch (err) {
        const msgText = err instanceof Error ? err.message : 'Unable to connect to backend';
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMsgId
              ? {
                ...msg,
                content: `Error reaching NexusQuery backend: ${msgText}.`,
                isStreaming: false,
              }
              : msg
          )
        );
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const q = params.get('q');
    if (q && handledQueryRef.current !== q) {
      handledQueryRef.current = q;
      handleSendMessage(q);
    }
  }, [location.search, handleSendMessage]);

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!loading) {
      handleSendMessage(input);
    }
  };

  return (
    <div className="h-[calc(100vh-110px)] flex gap-6 overflow-hidden">
      <div className="flex-1 bg-bg-card border border-bg-border rounded-xl flex flex-col overflow-hidden h-full">
        <div className="p-4 border-b border-bg-border shrink-0 flex items-center gap-3 bg-bg-hover/20">
          <div className="w-8 h-8 rounded-lg bg-brand-primary flex items-center justify-center text-white">
            <Sparkles className="w-4 h-4 text-indigo-100" />
          </div>
          <div>
            <h3 className="font-extrabold text-white text-sm">Enterprise Assistant Chat</h3>
            <p className="text-[10px] text-slate-500 font-semibold tracking-wider uppercase">
              Permission-Aware Hybrid RAG
            </p>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-4 max-w-3xl ${msg.role === 'user' ? 'ml-auto flex-row-reverse' : ''}`}
            >
              <div
                className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 text-xs font-bold ${msg.role === 'user'
                    ? 'bg-brand-accent/20 text-brand-accent border border-brand-accent/40'
                    : 'bg-brand-primary/20 text-brand-primary border border-brand-primary/40'
                  }`}
              >
                {msg.role === 'user' ? 'ME' : 'AI'}
              </div>

              <div className="space-y-4 min-w-0">
                <div
                  className={`p-4 rounded-2xl text-xs leading-relaxed ${msg.role === 'user'
                      ? 'bg-brand-primary text-white font-medium shadow-md shadow-brand-primary/10'
                      : 'bg-bg-hover/40 border border-bg-border/60 text-slate-200 select-text whitespace-pre-line'
                    }`}
                >
                  {msg.content}
                  {msg.isStreaming && (
                    <span className="inline-block w-1.5 h-3 ml-1 bg-brand-primary animate-pulse" />
                  )}
                </div>

                {msg.role === 'assistant' &&
                  !msg.isStreaming &&
                  (msg.citations || msg.confidence_score !== undefined) && (
                    <div className="pl-2 space-y-4 max-w-2xl">
                      {msg.confidence_score !== undefined && (
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">
                            Confidence Score:
                          </span>
                          <span
                            className={`px-2 py-0.5 rounded font-extrabold text-[10px] border ${msg.confidence_score >= 0.8
                                ? 'bg-brand-success/10 text-brand-success border-brand-success/20'
                                : msg.confidence_score >= 0.5
                                  ? 'bg-brand-warning/10 text-brand-warning border-brand-warning/20'
                                  : 'bg-brand-danger/10 text-brand-danger border-brand-danger/20'
                              }`}
                          >
                            {Math.round(msg.confidence_score * 100)}%
                          </span>
                        </div>
                      )}

                      {msg.citations && msg.citations.length > 0 && (
                        <div className="space-y-2">
                          <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider block">
                            Source Documents
                          </span>
                          <div className="flex flex-wrap gap-2">
                            {msg.citations.map((cit, idx) => (
                              <button
                                type="button"
                                key={cit.chunk_id ?? `${cit.document_id}-${idx}`}
                                onClick={() => setActiveCitation(cit)}
                                className="px-3 py-1.5 bg-bg-hover hover:bg-bg-hover/80 border border-bg-border rounded-xl text-slate-300 hover:text-white transition-all text-[11px] font-medium flex items-center gap-1.5"
                              >
                                {cit.type === 'file' && (
                                  <FileText className="w-3.5 h-3.5 text-brand-primary" />
                                )}
                                {cit.type === 'git' && (
                                  <GitBranch className="w-3.5 h-3.5 text-brand-success" />
                                )}
                                {(cit.type === 'wiki' || cit.type === 'web') && (
                                  <BookOpen className="w-3.5 h-3.5 text-brand-warning" />
                                )}
                                <span className="truncate max-w-[140px] font-bold">
                                  [{idx + 1}] {cit.title}
                                </span>
                                <ChevronRight className="w-3.5 h-3.5" />
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {msg.related_questions && msg.related_questions.length > 0 && (
                        <div className="space-y-2 pt-2">
                          <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider flex items-center gap-1">
                            <HelpCircle className="w-3 h-3 text-brand-primary" /> Suggested Follow-up
                          </span>
                          <div className="space-y-1.5">
                            {msg.related_questions.map((q, idx) => (
                              <button
                                type="button"
                                key={idx}
                                disabled={loading}
                                onClick={() => handleSendMessage(q)}
                                className="w-full text-left px-3 py-2 bg-bg-hover/10 hover:bg-bg-hover/50 border border-bg-border/60 hover:border-brand-primary/40 rounded-xl text-slate-300 hover:text-white transition-all flex items-center justify-between group"
                              >
                                <span>{q}</span>
                                <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-white transition-colors" />
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <form
          onSubmit={handleFormSubmit}
          className="p-4 border-t border-bg-border shrink-0 flex gap-2 bg-bg-hover/20"
        >
          <input
            type="text"
            required
            disabled={loading}
            placeholder="Ask natural language questions from documents, codebase directories or policies..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className="flex-1 bg-bg-hover border border-bg-border focus:border-brand-primary/80 focus:ring-1 focus:ring-brand-primary outline-none py-2.5 px-4 rounded-xl text-xs text-slate-200 placeholder-slate-600 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-5 py-2.5 bg-brand-primary hover:bg-brand-primaryHover disabled:bg-brand-primary/50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-brand-primary/10 transition-colors shrink-0"
          >
            {loading ? 'Thinking...' : 'Send'}
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>

      {activeCitation && (
        <div className="w-96 bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between overflow-y-auto h-full shrink-0">
          <div className="space-y-5">
            <div className="flex items-center justify-between border-b border-bg-border pb-3">
              <div>
                <h4 className="font-extrabold text-white text-sm">Source Document Inspector</h4>
                <p className="text-[9px] uppercase tracking-wider font-semibold text-slate-500 mt-0.5">
                  Citation Details
                </p>
              </div>
              <button
                type="button"
                onClick={() => setActiveCitation(null)}
                className="px-2.5 py-1.5 bg-bg-hover hover:bg-bg-hover/80 border border-bg-border text-slate-300 rounded-lg text-[10px]"
              >
                Close
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div className="p-3 bg-bg-hover/20 border border-bg-border rounded-xl space-y-2">
                <div className="flex items-center gap-2">
                  {activeCitation.type === 'file' && (
                    <FileText className="w-4 h-4 text-brand-primary" />
                  )}
                  {activeCitation.type === 'git' && (
                    <GitBranch className="w-4 h-4 text-brand-success" />
                  )}
                  {(activeCitation.type === 'wiki' || activeCitation.type === 'web') && (
                    <BookOpen className="w-4 h-4 text-brand-warning" />
                  )}
                  <span className="font-bold text-slate-200">{activeCitation.title}</span>
                </div>

                {activeCitation.file_path && (
                  <div className="text-[10px] text-slate-400 font-mono flex items-center gap-1 break-all">
                    <CornerDownRight className="w-3 h-3 text-slate-500 shrink-0" />
                    Path: {activeCitation.file_path}
                  </div>
                )}
                {activeCitation.source_url && (
                  <a
                    href={activeCitation.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-[10px] text-brand-primary hover:underline flex items-center gap-0.5 font-semibold mt-1"
                  >
                    View source link <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>

              <div>
                <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">
                  Indexed Content Snippet
                </span>
                <p className="text-slate-300 bg-bg-dark/45 border border-bg-border/40 p-3 rounded-xl font-mono text-[11px] leading-relaxed mt-1.5 max-h-[300px] overflow-y-auto whitespace-pre-wrap select-text border-l-2 border-l-brand-primary">
                  {activeCitation.chunk_content}
                </p>
              </div>

              <div className="flex items-center justify-between text-[10px] text-slate-500 font-semibold border-t border-bg-border/60 pt-3">
                <span>Match Strength</span>
                <span className="text-slate-300">
                  {Math.round(activeCitation.confidence * 100)}% Relevance
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
