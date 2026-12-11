import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart2,
  BookOpen,
  Bookmark,
  Database,
  GitBranch,
  Home,
  LogOut,
  MessageSquare,
  Rss,
  Settings,
  Shield,
  Sparkles,
  TrendingUp,
  UploadCloud,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ isOpen, onClose }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { to: '/', icon: Home, label: 'Home', end: true },
    { to: '/knowledge', icon: Database, label: 'Knowledge Hub' },
    { to: '/gitquery', icon: GitBranch, label: 'GitQuery' },
    { to: '/wikiquery', icon: BookOpen, label: 'WikiQuery' },
    { to: '/chat', icon: MessageSquare, label: 'AI Assistant' },
  ];

  const collabItems = [
    { to: '/contribute', icon: UploadCloud, label: 'Contribute' },
    { to: '/feed', icon: Rss, label: 'Feed' },
    { to: '/trending', icon: TrendingUp, label: 'Trending Posts' },
    { to: '/bookmarks', icon: Bookmark, label: 'Bookmarks' },
  ];

  const analyticsItems = [{ to: '/analytics', icon: BarChart2, label: 'Analytics' }];

  const renderLinks = (items: { to: string; icon: React.ComponentType<{ className?: string }>; label: string; end?: boolean }[]) =>
    items.map((item) => (
      <NavLink
        key={item.to}
        to={item.to}
        end={item.end}
        onClick={onClose}
        className={({ isActive }) =>
          `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-150 ${
            isActive
              ? 'bg-brand-primary/10 text-white border-l-2 border-brand-primary font-medium'
              : 'text-slate-400 hover:text-slate-100 hover:bg-bg-hover/40 border-l-2 border-transparent'
          }`
        }
      >
        <item.icon className="w-[18px] h-[18px]" />
        {item.label}
      </NavLink>
    ));

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-20 lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`w-64 bg-bg-card border-r border-bg-border flex flex-col h-screen fixed left-0 top-0 text-slate-300 z-30 transform transition-transform duration-200 ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-6 border-b border-bg-border flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-brand-primary flex items-center justify-center text-white shadow-md shadow-brand-primary/20">
              <Sparkles className="w-5 h-5 text-indigo-100" />
            </div>
            <div>
              <h1 className="font-bold text-white leading-tight tracking-tight">Nexus AI</h1>
              <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">
                Enterprise
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="lg:hidden p-1 text-slate-400 hover:text-white rounded-lg"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-7">
          <div>
            <span className="text-[10px] uppercase font-bold text-slate-500 tracking-widest px-3 block mb-3">
              Core Workspace
            </span>
            <nav className="space-y-1">{renderLinks(navItems)}</nav>
          </div>

          <div>
            <span className="text-[10px] uppercase font-bold text-slate-500 tracking-widest px-3 block mb-3">
              Collaborate
            </span>
            <nav className="space-y-1">{renderLinks(collabItems)}</nav>
          </div>

          <div>
            <span className="text-[10px] uppercase font-bold text-slate-500 tracking-widest px-3 block mb-3">
              Analytics
            </span>
            <nav className="space-y-1">{renderLinks(analyticsItems)}</nav>
          </div>

          {user?.role === 'Admin' && (
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-500 tracking-widest px-3 block mb-3">
                Admin Panel
              </span>
              <nav className="space-y-1">
                {renderLinks([{ to: '/admin', icon: Shield, label: 'Admin Console' }])}
              </nav>
            </div>
          )}
        </div>

        <div className="p-4 border-t border-bg-border bg-bg-card flex flex-col gap-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-9 h-9 rounded-full bg-brand-primary/20 border border-brand-primary/40 flex items-center justify-center text-brand-primary font-bold shrink-0">
                {user?.username ? user.username[0].toUpperCase() : 'U'}
              </div>
              <div className="overflow-hidden">
                <p className="text-sm font-semibold text-white truncate">
                  {user?.username || 'Guest'}
                </p>
                <p className="text-[10px] text-slate-400 truncate">
                  {user?.email || 'Not logged in'}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                onClose();
                navigate('/settings');
              }}
              aria-label="Settings"
              className="p-1.5 hover:bg-bg-hover rounded-lg text-slate-400 hover:text-white transition-colors shrink-0"
            >
              <Settings className="w-4 h-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="flex items-center justify-center gap-2 w-full py-2 bg-bg-hover/50 hover:bg-red-950/20 hover:text-red-400 rounded-lg text-xs font-semibold border border-bg-border transition-all duration-150"
          >
            <LogOut className="w-3.5 h-3.5" />
            Log Out
          </button>
        </div>
      </aside>
    </>
  );
};
