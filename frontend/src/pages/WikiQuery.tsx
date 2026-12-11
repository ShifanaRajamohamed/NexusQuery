import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowUpRight,
  BookOpen,
  CornerDownRight,
  Database,
  Globe,
  PlusCircle,
  RefreshCw,
  Search,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import {
  type Citation,
  type SearchResult,
  type WikiSource,
  extractApiError,
} from '../types/api';

export const WikiQuery: React.FC = () => {
  const { api } = useAuth();

  const [wikis, setWikis] = useState<WikiSource[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showAddModal, setShowAddModal] = useState(false);

  const [wikiTitle, setWikiTitle] = useState('');
  const [wikiType, setWikiType] = useState<'Confluence' | 'Notion' | 'Wiki'>('Confluence');
  const [wikiUrl, setWikiUrl] = useState('');
  const [connectLoading, setConnectLoading] = useState(false);

  const [wikiSearchQuery, setWikiSearchQuery] = useState('');
  const [wikiSearchResults, setWikiSearchResults] = useState<Citation[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);

  const fetchWikis = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<WikiSource[]>('/api/wiki/list');
      setWikis(res.data);
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to fetch wiki integrations'));
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchWikis();
  }, [fetchWikis]);

  useEffect(() => {
    const hasPending = wikis.some((w) => ['Pending', 'Fetching', 'Indexing'].includes(w.status));
    if (!hasPending) return;
    const timer = setInterval(fetchWikis, 3000);
    return () => clearInterval(timer);
  }, [wikis, fetchWikis]);

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!wikiTitle.trim() || !wikiUrl.trim()) return;
    setConnectLoading(true);
    setErrorMsg(null);
    try {
      await api.post('/api/wiki/connect', {
        title: wikiTitle.trim(),
        type: wikiType,
        source_url: wikiUrl.trim(),
      });
      setWikiTitle('');
      setWikiUrl('');
      setShowAddModal(false);
      fetchWikis();
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Wiki connection failed'));
    } finally {
      setConnectLoading(false);
    }
  };

  const handleSync = async (wikiId: number) => {
    setErrorMsg(null);
    try {
      await api.post(`/api/wiki/${wikiId}/sync`);
      fetchWikis();
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to trigger wiki sync'));
    }
  };

  const handleWikiSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!wikiSearchQuery.trim()) return;
    setSearchLoading(true);
    setErrorMsg(null);
    try {
      const res = await api.post<SearchResult>('/api/chat/query', {
        query: wikiSearchQuery.trim(),
      });
      setWikiSearchResults(res.data.citations);
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Wiki search failed'));
    } finally {
      setSearchLoading(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div className="flex flex-wrap justify-between items-center gap-4">
        <div>
          <h2 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-brand-primary" />
            WikiQuery Integrations
          </h2>
          <p className="text-slate-400 text-xs mt-1">
            Connect corporate documentation sites, Notion pages, or Confluence spaces.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 bg-brand-primary hover:bg-brand-primaryHover text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-brand-primary/10 transition-colors"
        >
          <PlusCircle className="w-3.5 h-3.5" />
          Add Wiki Integration
        </button>
      </div>

      {errorMsg && (
        <div className="p-3 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs flex gap-2 items-center">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1 bg-bg-card border border-bg-border rounded-xl p-5 space-y-4">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3">
            Workspace Integrations
          </h3>

          <div className="space-y-3.5">
            {loading && wikis.length === 0 ? (
              <div className="text-center py-6 text-slate-500 text-xs">Loading integrations...</div>
            ) : wikis.length === 0 ? (
              <div className="text-center py-6 text-slate-500 text-xs">
                No workspaces connected yet.
              </div>
            ) : (
              wikis.map((wiki) => (
                <div
                  key={wiki.id}
                  className="p-3.5 bg-bg-hover/20 border border-bg-border rounded-xl space-y-2 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-3 overflow-hidden pr-2">
                      <div className="w-8 h-8 rounded-lg bg-bg-hover flex items-center justify-center shrink-0 border border-bg-border/60">
                        <Globe className="w-4 h-4 text-brand-primary" />
                      </div>
                      <div className="overflow-hidden">
                        <h4 className="font-bold text-slate-200 truncate">{wiki.title}</h4>
                        <p className="text-[10px] text-slate-500 uppercase font-semibold mt-0.5 tracking-wider">
                          {wiki.type}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[8px] font-extrabold uppercase ${
                          wiki.status === 'Ready'
                            ? 'bg-brand-success/10 text-brand-success'
                            : wiki.status === 'Failed'
                            ? 'bg-brand-danger/10 text-brand-danger'
                            : 'bg-brand-warning/10 text-brand-warning animate-pulse'
                        }`}
                      >
                        {wiki.status}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleSync(wiki.id)}
                        aria-label={`Sync ${wiki.title}`}
                        className="p-1.5 hover:bg-bg-hover rounded hover:text-white transition-colors"
                      >
                        <RefreshCw className="w-3.5 h-3.5 text-slate-500" />
                      </button>
                    </div>
                  </div>
                  {wiki.status === 'Failed' && wiki.error_message && (
                    <p className="text-[10px] text-red-400">{wiki.error_message}</p>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          <div className="bg-bg-card border border-bg-border rounded-xl p-5 space-y-5">
            <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
              <Search className="w-4 h-4 text-brand-primary" />
              Query Integrations
            </h3>

            <form onSubmit={handleWikiSearch} className="flex gap-2">
              <input
                type="text"
                required
                placeholder="Ask questions (e.g. vacation policy or engineering SOP)..."
                value={wikiSearchQuery}
                onChange={(e) => setWikiSearchQuery(e.target.value)}
                className="flex-1 bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3.5 rounded-xl text-xs text-slate-200 placeholder-slate-600"
              />
              <button
                type="submit"
                disabled={searchLoading}
                className="px-5 py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:opacity-50 text-white rounded-xl text-xs font-semibold"
              >
                Search Wikis
              </button>
            </form>

            <div className="space-y-4">
              {searchLoading ? (
                <div className="flex flex-col items-center justify-center py-20 text-slate-500 gap-2">
                  <div className="w-6 h-6 border-2 border-brand-primary border-t-transparent rounded-full animate-spin" />
                  <p className="text-xs">Searching indexed articles...</p>
                </div>
              ) : wikiSearchResults.length > 0 ? (
                wikiSearchResults.map((match, i) => (
                  <div
                    key={match.chunk_id ?? i}
                    className="bg-bg-hover/20 border border-bg-border rounded-xl p-4 space-y-3"
                  >
                    <div className="flex justify-between items-center text-xs">
                      <span className="font-bold text-slate-300 flex items-center gap-1.5">
                        <CornerDownRight className="w-3.5 h-3.5 text-brand-primary" />{' '}
                        {match.title}
                      </span>
                      {match.source_url && (
                        <a
                          href={match.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-brand-primary hover:underline text-[10px] font-semibold flex items-center gap-0.5"
                        >
                          View source <ArrowUpRight className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                    <p className="text-slate-300 font-mono text-[11px] leading-relaxed bg-bg-dark/45 border border-bg-border/40 p-2.5 rounded-lg whitespace-pre-wrap">
                      {match.chunk_content}
                    </p>
                  </div>
                ))
              ) : (
                <div className="text-center py-16 text-slate-500 text-xs flex flex-col items-center gap-1">
                  <Database className="w-8 h-8 stroke-[1.2] text-slate-600 mb-1" />
                  No query results displayed yet. Connect a wiki source and search above.
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {showAddModal && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleConnect}
            className="w-full max-w-md bg-bg-card border border-bg-border shadow-2xl rounded-2xl p-6 space-y-4 text-xs"
          >
            <h3 className="font-extrabold text-white text-base">Add Workspace Integration</h3>
            <p className="text-slate-400 text-[11px]">
              Enter a public HTTPS wiki/documentation URL, or <code className="text-brand-primary">demo://wiki</code> to index sample SOP articles.
            </p>

            <div className="space-y-3">
              <div>
                <label className="block text-slate-400 font-semibold mb-1">Integration Title</label>
                <input
                  type="text"
                  required
                  placeholder="Engineering Knowledge Wiki"
                  value={wikiTitle}
                  onChange={(e) => setWikiTitle(e.target.value)}
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">Source Type</label>
                <select
                  value={wikiType}
                  onChange={(e) =>
                    setWikiType(e.target.value as 'Confluence' | 'Notion' | 'Wiki')
                  }
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-2.5 rounded-lg text-slate-200"
                >
                  <option value="Confluence">Confluence</option>
                  <option value="Notion">Notion</option>
                  <option value="Wiki">Custom Wiki</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">
                  Workspace Link (HTTPS or demo://)
                </label>
                <input
                  type="text"
                  required
                  placeholder="https://docs.example.com"
                  value={wikiUrl}
                  onChange={(e) => setWikiUrl(e.target.value)}
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>
            </div>

            <div className="flex gap-3 pt-3">
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="flex-1 py-2 border border-bg-border hover:bg-bg-hover rounded-xl font-bold text-slate-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={connectLoading}
                className="flex-1 py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:bg-brand-primary/50 text-white font-bold rounded-xl"
              >
                {connectLoading ? 'Connecting...' : 'Integrate & Index'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
