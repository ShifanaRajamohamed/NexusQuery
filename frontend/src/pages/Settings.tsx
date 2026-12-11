import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle, Cpu, Lock, Save, Settings as SettingsIcon, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { type SystemStatus } from '../types/api';

export const Settings: React.FC = () => {
  const { user, api, changePassword } = useAuth();

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [savingPassword, setSavingPassword] = useState(false);

  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await api.get<SystemStatus>('/api/dashboard/system-status');
        setSystemStatus(res.data);
      } catch {
        // non-blocking
      }
    };
    fetchStatus();
  }, [api]);

  const handlePasswordUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg(null);
    setErrorMsg(null);
    setSavingPassword(true);

    try {
      await changePassword(currentPassword, newPassword);
      setStatusMsg('Password updated successfully.');
      setCurrentPassword('');
      setNewPassword('');
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to update password');
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h2 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-brand-primary" />
          System Settings
        </h2>
        <p className="text-slate-400 text-xs mt-1">
          Inspect your account profile, AI pipeline configuration, and update your password.
        </p>
      </div>

      {statusMsg && (
        <div className="p-3 bg-emerald-950/20 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs flex gap-2 items-center">
          <CheckCircle className="w-4 h-4 shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-3 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs flex gap-2 items-center">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-bg-card border border-bg-border rounded-xl p-5 space-y-4">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
            <User className="w-4 h-4 text-brand-primary" />
            Profile Details
          </h3>

          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <span className="block text-slate-500 font-bold uppercase tracking-wider mb-1">
                  Username
                </span>
                <p className="text-slate-200 p-2 bg-bg-hover/40 rounded-lg border border-bg-border/60 font-semibold">
                  {user?.username}
                </p>
              </div>
              <div>
                <span className="block text-slate-500 font-bold uppercase tracking-wider mb-1">
                  Email
                </span>
                <p className="text-slate-200 p-2 bg-bg-hover/40 rounded-lg border border-bg-border/60 font-semibold truncate">
                  {user?.email}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <span className="block text-slate-500 font-bold uppercase tracking-wider mb-1">
                  Department
                </span>
                <p className="text-slate-200 p-2 bg-bg-hover/40 rounded-lg border border-bg-border/60 font-semibold">
                  {user?.department}
                </p>
              </div>
              <div>
                <span className="block text-slate-500 font-bold uppercase tracking-wider mb-1">
                  Access Role
                </span>
                <p className="text-slate-200 p-2 bg-bg-hover/40 rounded-lg border border-bg-border/60 font-semibold">
                  {user?.role}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 space-y-4">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-brand-success" />
            Server AI &amp; Vector Engine Status
          </h3>

          <div className="space-y-3 text-xs">
            <p className="text-slate-400">
              AI synthesis and embedding keys are configured server-side via environment variables.
            </p>
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3 bg-bg-hover/30 border border-bg-border/60 rounded-lg">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">
                  Embedding Model
                </span>
                <span className="text-slate-200 font-semibold mt-1 block">
                  {systemStatus?.embedding_model || 'all-MiniLM-L6-v2'}
                </span>
              </div>
              <div className="p-3 bg-bg-hover/30 border border-bg-border/60 rounded-lg">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">
                  Embedding Mode
                </span>
                <span className="text-brand-success font-semibold mt-1 block capitalize">
                  {systemStatus?.embedding_mode || 'Checking...'} (
                  {systemStatus?.embedding_dimension ?? 384}d)
                </span>
              </div>
              <div className="p-3 bg-bg-hover/30 border border-bg-border/60 rounded-lg">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">
                  Answer Synthesis
                </span>
                <span className="text-slate-200 font-semibold mt-1 block">
                  {systemStatus?.llm_model || 'Checking...'}
                </span>
              </div>
              <div className="p-3 bg-bg-hover/30 border border-bg-border/60 rounded-lg">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">
                  FAISS Vectors
                </span>
                <span className="text-slate-200 font-semibold mt-1 block">
                  {systemStatus?.faiss_vectors ?? 0}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-bg-card border border-bg-border rounded-xl p-5 space-y-4">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
            <Lock className="w-4 h-4 text-brand-primary" />
            Update Password
          </h3>

          <form onSubmit={handlePasswordUpdate} className="space-y-4 text-xs">
            <div className="space-y-3">
              <div>
                <label className="block text-slate-400 font-semibold mb-1">
                  Current Password
                </label>
                <input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>
              <div>
                <label className="block text-slate-400 font-semibold mb-1">New Password</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={savingPassword}
              className="px-4 py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:opacity-50 text-white rounded-lg font-bold flex items-center gap-1.5 transition-colors"
            >
              <Save className="w-3.5 h-3.5" />
              {savingPassword ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
