import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  ArrowUp,
  BookOpen,
  FileCode,
  FileText,
  GitBranch,
  MessageSquare,
  PlusCircle,
  Sparkles,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { type DashboardMetrics } from '../types/api';

const EMPTY_METRICS: DashboardMetrics = {
  total_docs: 0,
  total_repos: 0,
  total_wikis: 0,
  total_users: 0,
  today_searches: 0,
  total_searches: 0,
  activities: [],
  trending: [],
  trending_posts: [],
};

export const Dashboard: React.FC = () => {
  const { api } = useAuth();
  const navigate = useNavigate();

  const [metrics, setMetrics] = useState<DashboardMetrics>(EMPTY_METRICS);
  const [daysWindow, setDaysWindow] = useState<number>(7);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchMetrics = useCallback(async () => {
    try {
      const res = await api.get<DashboardMetrics>('/api/dashboard/metrics', {
        params: { days: daysWindow },
      });
      setMetrics(res.data);
    } catch (err) {
      console.error('Failed fetching dashboard metrics:', err);
    } finally {
      setLoading(false);
    }
  }, [api, daysWindow]);

  useEffect(() => {
    fetchMetrics();
  }, [fetchMetrics]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    navigate(`/chat?q=${encodeURIComponent(searchQuery.trim())}`);
  };

  const handleQuickAction = (actionQuery: string) => {
    if (actionQuery === 'Upload') {
      navigate('/knowledge');
    } else if (actionQuery === 'Create Post') {
      navigate('/feed');
    } else {
      navigate(`/chat?q=${encodeURIComponent(actionQuery)}`);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div className="flex flex-col items-center justify-center text-center pt-6 pb-4">
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-brand-primary to-indigo-400 flex items-center justify-center text-white mb-4 shadow-xl shadow-brand-primary/20">
          <Sparkles className="w-7 h-7 text-indigo-100 animate-pulse-subtle" />
        </div>
        <h2 className="text-3xl font-extrabold text-white tracking-tight">
          How can I <span className="text-brand-primary">help you</span> today?
        </h2>
        <p className="text-slate-400 text-sm mt-2 max-w-lg">
          Search across your organization&apos;s knowledge, repositories, documents, and wikis.
        </p>

        <form onSubmit={handleSearchSubmit} className="w-full max-w-3xl mt-8">
          <div className="bg-bg-card border border-bg-border focus-within:border-brand-primary/80 focus-within:ring-1 focus-within:ring-brand-primary rounded-2xl p-4 shadow-2xl transition-all flex flex-col gap-3">
            <input
              type="text"
              placeholder="Ask anything from your knowledge base..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent text-white placeholder-slate-500 outline-none w-full text-sm"
            />
            <div className="flex items-center justify-between border-t border-bg-border/60 pt-3">
              <span className="text-[11px] text-slate-500">
                Hybrid RAG search across documents, Git repositories, and wikis
              </span>
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => navigate('/knowledge')}
                  className="px-4 py-2 bg-bg-hover hover:bg-bg-hover/80 text-slate-200 border border-bg-border rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors"
                >
                  <PlusCircle className="w-3.5 h-3.5" />
                  Upload
                </button>
                <button
                  type="submit"
                  disabled={!searchQuery.trim()}
                  className="px-5 py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-brand-primary/10 transition-colors"
                >
                  Send
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </form>

        <div className="flex flex-wrap gap-2.5 justify-center mt-6 max-w-2xl">
          <button
            type="button"
            onClick={() => handleQuickAction('Summarize indexed documents')}
            className="px-3.5 py-1.5 bg-bg-card hover:bg-bg-hover border border-bg-border rounded-xl text-xs text-slate-300 flex items-center gap-2 hover:text-white transition-all font-medium"
          >
            <FileText className="w-3.5 h-3.5 text-brand-primary" />
            Search Documents
          </button>
          <button
            type="button"
            onClick={() => handleQuickAction('Explain authentication flow')}
            className="px-3.5 py-1.5 bg-bg-card hover:bg-bg-hover border border-bg-border rounded-xl text-xs text-slate-300 flex items-center gap-2 hover:text-white transition-all font-medium"
          >
            <GitBranch className="w-3.5 h-3.5 text-brand-success" />
            Ask Code Repo
          </button>
          <button
            type="button"
            onClick={() => handleQuickAction('Leave policy for employees')}
            className="px-3.5 py-1.5 bg-bg-card hover:bg-bg-hover border border-bg-border rounded-xl text-xs text-slate-300 flex items-center gap-2 hover:text-white transition-all font-medium"
          >
            <BookOpen className="w-3.5 h-3.5 text-brand-warning" />
            Search Wiki
          </button>
          <button
            type="button"
            onClick={() => handleQuickAction('Explain auth.py code')}
            className="px-3.5 py-1.5 bg-bg-card hover:bg-bg-hover border border-bg-border rounded-xl text-xs text-slate-300 flex items-center gap-2 hover:text-white transition-all font-medium"
          >
            <FileCode className="w-3.5 h-3.5 text-slate-400" />
            Explain Code
          </button>
          <button
            type="button"
            onClick={() => handleQuickAction('Create Post')}
            className="px-3.5 py-1.5 bg-bg-card hover:bg-bg-hover border border-bg-border rounded-xl text-xs text-slate-300 flex items-center gap-2 hover:text-white transition-all font-medium"
          >
            <PlusCircle className="w-3.5 h-3.5 text-brand-primary" />
            Create Post
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div className="p-2 bg-brand-primary/10 rounded-lg text-brand-primary">
              <FileText className="w-5 h-5" />
            </div>
            <span className="text-[10px] text-slate-500 font-semibold uppercase">Live</span>
          </div>
          <div className="mt-4">
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
              Documents &amp; Web
            </span>
            <p className="text-2xl font-bold text-white mt-1">
              {loading ? '—' : metrics.total_docs}
            </p>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div className="p-2 bg-brand-success/10 rounded-lg text-brand-success">
              <GitBranch className="w-5 h-5" />
            </div>
            <span className="text-[10px] text-slate-500 font-semibold uppercase">Live</span>
          </div>
          <div className="mt-4">
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
              Repositories Connected
            </span>
            <p className="text-2xl font-bold text-white mt-1">
              {loading ? '—' : metrics.total_repos}
            </p>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div className="p-2 bg-brand-warning/10 rounded-lg text-brand-warning">
              <BookOpen className="w-5 h-5" />
            </div>
            <span className="text-[10px] text-slate-500 font-semibold uppercase">Live</span>
          </div>
          <div className="mt-4">
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
              Wiki Pages Indexed
            </span>
            <p className="text-2xl font-bold text-white mt-1">
              {loading ? '—' : metrics.total_wikis}
            </p>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div className="p-2 bg-brand-primary/10 rounded-lg text-brand-primary">
              <MessageSquare className="w-5 h-5" />
            </div>
            <span className="text-[10px] text-slate-500 font-semibold uppercase">
              Today: {metrics.today_searches}
            </span>
          </div>
          <div className="mt-4">
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
              Total Queries
            </span>
            <p className="text-2xl font-bold text-white mt-1">
              {loading ? '—' : metrics.total_searches}
            </p>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div className="p-2 bg-brand-accent/10 rounded-lg text-brand-accent">
              <Users className="w-5 h-5" />
            </div>
            <span className="text-[10px] text-slate-500 font-semibold uppercase">Live</span>
          </div>
          <div className="mt-4">
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
              Active Users
            </span>
            <p className="text-2xl font-bold text-white mt-1">
              {loading ? '—' : metrics.total_users}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-bg-card border border-bg-border rounded-xl p-6 flex flex-col h-[390px]">
          <div className="flex items-center justify-between border-b border-bg-border/60 pb-3">
            <h3 className="font-bold text-white text-sm">Recent Activity</h3>
            <button
              type="button"
              onClick={() => navigate('/analytics')}
              className="text-xs text-slate-400 hover:text-white font-medium"
            >
              Analytics
            </button>
          </div>
          <div className="mt-4 space-y-4 overflow-y-auto flex-1 pr-1">
            {metrics.activities.length === 0 ? (
              <div className="text-center py-16 text-slate-500 text-xs">
                No activity recorded yet. Upload a document or run a query to get started.
              </div>
            ) : (
              metrics.activities.slice(0, 5).map((act) => (
                <div key={act.id} className="flex gap-3 text-xs">
                  <div className="w-8 h-8 rounded-lg bg-bg-hover flex items-center justify-center shrink-0 border border-bg-border/60 text-slate-400">
                    {act.type === 'doc' && <FileText className="w-4 h-4 text-brand-primary" />}
                    {act.type === 'git' && <GitBranch className="w-4 h-4 text-brand-success" />}
                    {act.type === 'contrib' && <PlusCircle className="w-4 h-4 text-brand-accent" />}
                    {act.type === 'wiki' && <BookOpen className="w-4 h-4 text-brand-warning" />}
                  </div>
                  <div className="flex-1 overflow-hidden">
                    <p className="font-medium text-slate-200 truncate">{act.description}</p>
                    <p className="text-slate-400 mt-0.5 truncate">{act.username}</p>
                  </div>
                  <span className="text-[10px] text-slate-500 whitespace-nowrap">
                    {new Date(act.timestamp).toLocaleDateString()}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-6 flex flex-col h-[390px]">
          <div className="flex items-center justify-between border-b border-bg-border/60 pb-3">
            <h3 className="font-bold text-white text-sm">Popular Searches</h3>
            <select
              value={daysWindow}
              onChange={(e) => setDaysWindow(Number(e.target.value))}
              className="bg-bg-hover border border-bg-border outline-none text-xs text-slate-300 px-2.5 py-1 rounded-lg"
            >
              <option value={7}>Last 7 Days</option>
              <option value={30}>Last 30 Days</option>
            </select>
          </div>
          <div className="mt-4 space-y-3 overflow-y-auto flex-1 pr-1">
            {metrics.trending.length === 0 ? (
              <div className="text-center py-16 text-slate-500 text-xs">
                No searches recorded in the last {daysWindow} days.
              </div>
            ) : (
              metrics.trending.slice(0, 5).map((search, i) => (
                <button
                  type="button"
                  key={`${search.query}-${i}`}
                  onClick={() => handleQuickAction(search.query)}
                  className="w-full flex items-center justify-between p-2.5 bg-bg-hover/20 hover:bg-bg-hover border border-bg-border/40 hover:border-bg-border rounded-xl text-left transition-all text-xs gap-2"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="font-bold text-slate-500 w-4 text-center shrink-0">
                      {i + 1}
                    </span>
                    <span className="text-slate-300 font-medium truncate">{search.query}</span>
                  </div>
                  <span className="px-2 py-0.5 bg-brand-primary/10 text-brand-primary rounded-md font-bold text-[10px] shrink-0">
                    {search.count}
                  </span>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-6 flex flex-col h-[390px]">
          <div className="flex items-center justify-between border-b border-bg-border/60 pb-3">
            <h3 className="font-bold text-white text-sm">Trending Posts</h3>
            <button
              type="button"
              onClick={() => navigate('/trending')}
              className="text-xs text-slate-400 hover:text-white font-medium"
            >
              View All
            </button>
          </div>
          <div className="mt-4 space-y-3.5 overflow-y-auto flex-1 pr-1">
            {metrics.trending_posts.length === 0 ? (
              <div className="text-center py-16 text-slate-500 text-xs">
                No feed posts yet. Share an update or question in the Collaborative Feed.
              </div>
            ) : (
              metrics.trending_posts.map((post) => (
                <div
                  key={post.id}
                  className="flex gap-3 text-xs border-b border-bg-border/30 last:border-0 pb-3 last:pb-0"
                >
                  <div className="flex flex-col items-center justify-center bg-bg-hover/40 px-2 py-1 rounded-lg border border-bg-border/60 h-10 shrink-0">
                    <ArrowUp className="w-3.5 h-3.5 text-brand-success" />
                    <span className="font-bold text-[10px] text-slate-300 mt-0.5">
                      {post.upvotes}
                    </span>
                  </div>
                  <div className="flex-1 overflow-hidden">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => navigate('/feed')}
                        className="font-bold text-slate-200 hover:text-brand-primary text-left truncate"
                      >
                        {post.title}
                      </button>
                      <span className="px-1.5 py-0.5 rounded text-[8px] font-extrabold uppercase bg-brand-primary/10 text-brand-primary border border-brand-primary/20 shrink-0">
                        {post.type}
                      </span>
                    </div>
                    <p className="text-[10px] text-slate-500 mt-1">
                      {post.author_username} • {new Date(post.created_at).toLocaleDateString()} •{' '}
                      {post.comment_count} comments
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
