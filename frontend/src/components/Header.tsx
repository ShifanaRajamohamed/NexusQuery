import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Bell, Circle, Menu, Search, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { type NotificationItem } from '../types/api';

interface HeaderProps {
  onMenuClick: () => void;
}

export const Header: React.FC<HeaderProps> = ({ onMenuClick }) => {
  const { user, api } = useAuth();
  const navigate = useNavigate();

  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [showSearchModal, setShowSearchModal] = useState(false);
  const [quickQuery, setQuickQuery] = useState('');

  const dropdownRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  const fetchNotifications = useCallback(async () => {
    if (!user) return;
    try {
      const res = await api.get<NotificationItem[]>('/api/notifications/list');
      setNotifications(res.data);
    } catch {
      // Notification polling silently skips transient errors
    }
  }, [user, api]);

  useEffect(() => {
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 15000);
    return () => clearInterval(interval);
  }, [fetchNotifications]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setShowSearchModal(true);
      } else if (e.key === 'Escape') {
        setShowSearchModal(false);
        setShowDropdown(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  useEffect(() => {
    if (showSearchModal) {
      setTimeout(() => searchInputRef.current?.focus(), 0);
    }
  }, [showSearchModal]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkAllRead = async () => {
    try {
      await api.post('/api/notifications/read-all');
      fetchNotifications();
    } catch {
      // ignore
    }
  };

  const handleMarkOneRead = async (notifId: number) => {
    try {
      await api.post(`/api/notifications/${notifId}/read`);
      setNotifications((prev) =>
        prev.map((n) => (n.id === notifId ? { ...n, is_read: true } : n))
      );
    } catch {
      // ignore
    }
  };

  const handleQuickSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = quickQuery.trim();
    if (!trimmed) return;
    setShowSearchModal(false);
    setQuickQuery('');
    navigate(`/chat?q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <>
      <header className="h-16 border-b border-bg-border bg-bg-card/85 backdrop-blur-md flex items-center justify-between px-4 lg:px-8 sticky top-0 z-10 w-full gap-4">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onMenuClick}
            aria-label="Toggle navigation menu"
            className="lg:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-bg-hover"
          >
            <Menu className="w-5 h-5" />
          </button>

          <button
            type="button"
            onClick={() => setShowSearchModal(true)}
            className="flex items-center justify-between gap-2 text-slate-400 hover:text-slate-200 bg-bg-hover/40 hover:bg-bg-hover/70 px-3.5 py-1.5 rounded-lg border border-bg-border w-56 sm:w-80 text-xs transition-colors"
          >
            <span className="flex items-center gap-2 truncate">
              <Search className="w-4 h-4 text-slate-500 shrink-0" />
              <span className="truncate">Search knowledge base...</span>
            </span>
            <span className="hidden sm:flex items-center gap-1 shrink-0">
              <kbd className="bg-bg-border px-1.5 py-0.5 rounded font-mono text-[10px]">Ctrl</kbd>
              <kbd className="bg-bg-border px-1.5 py-0.5 rounded font-mono text-[10px]">K</kbd>
            </span>
          </button>
        </div>

        <div className="flex items-center gap-3 sm:gap-4">
          {user?.department && (
            <div className="hidden sm:block px-2.5 py-1 bg-brand-primary/10 border border-brand-primary/30 rounded-full text-xs font-semibold text-brand-primary">
              Dept: {user.department}
            </div>
          )}

          <div className="relative" ref={dropdownRef}>
            <button
              type="button"
              onClick={() => setShowDropdown((prev) => !prev)}
              aria-label="Notifications"
              className="p-2 hover:bg-bg-hover rounded-lg text-slate-400 hover:text-white transition-colors relative"
            >
              <Bell className="w-[18px] h-[18px]" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-4 h-4 bg-brand-danger text-[9px] text-white rounded-full flex items-center justify-center font-bold">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            {showDropdown && (
              <div className="absolute right-0 mt-3 w-80 bg-bg-card border border-bg-border shadow-2xl rounded-xl z-30 p-2 text-slate-300">
                <div className="flex items-center justify-between p-3 border-b border-bg-border">
                  <span className="font-bold text-white text-sm">Notifications</span>
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={handleMarkAllRead}
                      className="text-xs text-brand-primary hover:underline font-semibold"
                    >
                      Mark all read
                    </button>
                  )}
                </div>
                <div className="max-h-64 overflow-y-auto py-1">
                  {notifications.length === 0 ? (
                    <div className="text-center py-6 text-slate-500 text-xs flex flex-col items-center gap-1">
                      <Circle className="w-6 h-6 stroke-[1.5]" />
                      No notifications
                    </div>
                  ) : (
                    notifications.map((n) => (
                      <button
                        type="button"
                        key={n.id}
                        onClick={() => !n.is_read && handleMarkOneRead(n.id)}
                        className={`w-full text-left p-3 border-b border-bg-border/40 last:border-0 hover:bg-bg-hover/30 transition-all flex gap-3 text-xs ${
                          !n.is_read ? 'bg-brand-primary/5' : ''
                        }`}
                      >
                        <AlertCircle
                          className={`w-4 h-4 mt-0.5 shrink-0 ${
                            !n.is_read ? 'text-brand-primary' : 'text-slate-500'
                          }`}
                        />
                        <div className="min-w-0">
                          <p className="font-medium text-slate-200 truncate">{n.title}</p>
                          <p className="text-slate-400 mt-0.5 line-clamp-2">{n.message}</p>
                        </div>
                      </button>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2 border-l border-bg-border pl-3 sm:pl-4">
            <div className="w-8 h-8 rounded-full bg-brand-accent/20 text-brand-accent font-semibold flex items-center justify-center border border-brand-accent/30 text-xs">
              {user?.username ? user.username.substring(0, 2).toUpperCase() : 'U'}
            </div>
          </div>
        </div>
      </header>

      {showSearchModal && (
        <div
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-start justify-center pt-24 p-4"
          onClick={() => setShowSearchModal(false)}
        >
          <form
            onSubmit={handleQuickSearchSubmit}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-xl bg-bg-card border border-bg-border shadow-2xl rounded-2xl p-4 space-y-3"
          >
            <div className="flex items-center justify-between text-xs text-slate-400 px-1">
              <span className="font-semibold uppercase tracking-wider">Quick AI Knowledge Search</span>
              <button
                type="button"
                onClick={() => setShowSearchModal(false)}
                className="p-1 hover:bg-bg-hover rounded-lg text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={quickQuery}
                  onChange={(e) => setQuickQuery(e.target.value)}
                  placeholder="Ask anything across documents, code repos, and wikis..."
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2.5 pl-10 pr-4 rounded-xl text-sm text-white placeholder-slate-500"
                />
              </div>
              <button
                type="submit"
                disabled={!quickQuery.trim()}
                className="px-4 py-2.5 bg-brand-primary hover:bg-brand-primaryHover disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5"
              >
                Ask
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
};
