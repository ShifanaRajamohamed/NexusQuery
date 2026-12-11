import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Check,
  Database,
  KeyRound,
  RefreshCw,
  Shield,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import {
  type AuditLog,
  type SystemStatus,
  type User,
  type UserRole,
  extractApiError,
} from '../types/api';

export const AdminConsole: React.FC = () => {
  const { api, user } = useAuth();

  const [usersList, setUsersList] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [usersLoading, setUsersLoading] = useState(false);
  const [auditsLoading, setAuditsLoading] = useState(false);

  const [reindexing, setReindexing] = useState(false);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const [resetTarget, setResetTarget] = useState<User | null>(null);
  const [resetPasswordInput, setResetPasswordInput] = useState('');
  const [resetSaving, setResetSaving] = useState(false);

  const fetchUsers = useCallback(async () => {
    setUsersLoading(true);
    try {
      const res = await api.get<User[]>('/api/admin/users');
      setUsersList(res.data);
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to fetch users'));
    } finally {
      setUsersLoading(false);
    }
  }, [api]);

  const fetchAudits = useCallback(async () => {
    setAuditsLoading(true);
    try {
      const res = await api.get<AuditLog[]>('/api/admin/audit-logs');
      setAuditLogs(res.data);
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to fetch audit logs'));
    } finally {
      setAuditsLoading(false);
    }
  }, [api]);

  const fetchSystemStatus = useCallback(async () => {
    try {
      const res = await api.get<SystemStatus>('/api/dashboard/system-status');
      setSystemStatus(res.data);
    } catch {
      // non-blocking
    }
  }, [api]);

  useEffect(() => {
    if (user?.role === 'Admin') {
      fetchUsers();
      fetchAudits();
      fetchSystemStatus();
    }
  }, [user, fetchUsers, fetchAudits, fetchSystemStatus]);

  const showSuccess = (msg: string) => {
    setActionError(null);
    setActionSuccess(msg);
    setTimeout(() => setActionSuccess(null), 3500);
  };

  const handleRoleChange = async (userId: number, nextRole: UserRole) => {
    try {
      await api.put(`/api/admin/users/${userId}/role`, null, { params: { role: nextRole } });
      showSuccess(`User role updated to ${nextRole}`);
      fetchUsers();
      fetchAudits();
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to update role'));
    }
  };

  const handleToggleStatus = async (userId: number, currentActive: boolean) => {
    try {
      await api.put(`/api/admin/users/${userId}/status`, null, {
        params: { is_active: !currentActive },
      });
      showSuccess(`User status updated to ${!currentActive ? 'Active' : 'Inactive'}`);
      fetchUsers();
      fetchAudits();
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to adjust user status'));
    }
  };

  const handleAdminPasswordReset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetTarget || !resetPasswordInput) return;
    setResetSaving(true);
    try {
      await api.post(`/api/admin/users/${resetTarget.id}/reset-password`, {
        new_password: resetPasswordInput,
      });
      showSuccess(`Password reset for ${resetTarget.username}`);
      setResetTarget(null);
      setResetPasswordInput('');
      fetchAudits();
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to reset user password'));
    } finally {
      setResetSaving(false);
    }
  };

  const triggerReindex = async () => {
    setReindexing(true);
    try {
      await api.post('/api/admin/reindex');
      showSuccess('Vector database re-indexing triggered in background.');
      fetchAudits();
      setTimeout(fetchSystemStatus, 1500);
    } catch (err) {
      setActionError(extractApiError(err, 'Failed to trigger re-index'));
    } finally {
      setReindexing(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h2 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
          <Shield className="w-5 h-5 text-brand-primary" />
          Admin Console
        </h2>
        <p className="text-slate-400 text-xs mt-1">
          Manage user roles, account status, password resets, audit logs, and FAISS vector indexing.
        </p>
      </div>

      {actionSuccess && (
        <div className="p-3 bg-emerald-950/20 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs flex gap-2 items-center">
          <Check className="w-4 h-4 shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}

      {actionError && (
        <div className="p-3 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs flex gap-2 items-center">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-bg-card border border-bg-border rounded-xl p-6 space-y-4">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
            <Users className="w-4 h-4 text-brand-primary" />
            User Management &amp; Scopes
          </h3>

          <div className="overflow-x-auto text-xs">
            {usersLoading ? (
              <div className="text-center py-10 text-slate-500">Fetching users...</div>
            ) : (
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="text-slate-500 border-b border-bg-border/60">
                    <th className="pb-3 font-semibold">User</th>
                    <th className="pb-3 font-semibold">Department</th>
                    <th className="pb-3 font-semibold">Role</th>
                    <th className="pb-3 font-semibold">Status</th>
                    <th className="pb-3 font-semibold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {usersList.map((u) => (
                    <tr
                      key={u.id}
                      className="border-b border-bg-border/40 last:border-0 hover:bg-bg-hover/20 transition-all"
                    >
                      <td className="py-3 font-medium text-slate-200">
                        <p>{u.username}</p>
                        <p className="text-[10px] text-slate-500">{u.email}</p>
                      </td>
                      <td className="py-3 text-slate-300">{u.department}</td>
                      <td className="py-3 text-slate-400">
                        <select
                          value={u.role}
                          onChange={(e) => handleRoleChange(u.id, e.target.value as UserRole)}
                          className="bg-bg-hover border border-bg-border rounded px-1.5 py-0.5 text-slate-300 outline-none"
                        >
                          <option value="Employee">Employee</option>
                          <option value="Team Lead">Team Lead</option>
                          <option value="Admin">Admin</option>
                        </select>
                      </td>
                      <td className="py-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[8px] font-bold uppercase ${
                            u.is_active
                              ? 'bg-brand-success/10 text-brand-success'
                              : 'bg-brand-danger/10 text-brand-danger'
                          }`}
                        >
                          {u.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="py-3 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            type="button"
                            onClick={() => {
                              setResetTarget(u);
                              setResetPasswordInput('');
                            }}
                            title="Reset Password"
                            className="p-1.5 rounded bg-bg-hover border border-bg-border text-slate-300 hover:text-white transition-colors"
                          >
                            <KeyRound className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            disabled={u.id === user?.id}
                            onClick={() => handleToggleStatus(u.id, u.is_active)}
                            className={`px-2.5 py-1 rounded text-[10px] font-bold transition-all disabled:opacity-40 ${
                              u.is_active
                                ? 'bg-red-950/20 text-red-400 border border-red-500/20 hover:bg-brand-danger hover:text-white hover:border-brand-danger'
                                : 'bg-emerald-950/20 text-emerald-400 border border-emerald-500/20 hover:bg-brand-success hover:text-white hover:border-brand-success'
                            }`}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        <div className="lg:col-span-1 bg-bg-card border border-bg-border rounded-xl p-5 space-y-4 h-fit">
          <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
            <Database className="w-4 h-4 text-brand-success" />
            FAISS Index Management
          </h3>

          <div className="p-3 bg-bg-hover/20 border border-bg-border rounded-xl space-y-2 text-xs">
            <div className="flex justify-between items-center text-[10px]">
              <span className="text-slate-500 uppercase font-bold">Vector Database</span>
              <span className="text-brand-success font-semibold">ONLINE</span>
            </div>
            <p className="text-slate-300">
              Vectors indexed: <strong>{systemStatus?.faiss_vectors ?? 0}</strong> • Dimension:{' '}
              <strong>{systemStatus?.embedding_dimension ?? 384}d</strong>
            </p>
            <p className="text-[11px] text-slate-400">
              Mode: {systemStatus?.embedding_mode ?? 'loading'} ({systemStatus?.embedding_model ?? 'all-MiniLM-L6-v2'})
            </p>
          </div>

          <button
            type="button"
            onClick={triggerReindex}
            disabled={reindexing}
            className="w-full py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:bg-brand-primary/50 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-2 shadow-md shadow-brand-primary/10 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${reindexing ? 'animate-spin' : ''}`} />
            {reindexing ? 'RE-INDEXING DATABASE...' : 'FORCE RE-INDEX FAISS'}
          </button>
        </div>
      </div>

      <div className="bg-bg-card border border-bg-border rounded-xl p-6 space-y-4">
        <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
          <Activity className="w-4 h-4 text-brand-warning" />
          Audit Logs
        </h3>

        <div className="overflow-x-auto text-xs max-h-[320px]">
          {auditsLoading ? (
            <div className="text-center py-10 text-slate-500">Fetching audit logs...</div>
          ) : auditLogs.length === 0 ? (
            <div className="text-center py-10 text-slate-500">No audit events recorded yet.</div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-slate-500 border-b border-bg-border/60">
                  <th className="pb-3 font-semibold">Timestamp</th>
                  <th className="pb-3 font-semibold">User</th>
                  <th className="pb-3 font-semibold">Action</th>
                  <th className="pb-3 font-semibold">Details</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log) => (
                  <tr
                    key={log.id}
                    className="border-b border-bg-border/40 last:border-0 hover:bg-bg-hover/20 transition-all font-mono text-[10.5px]"
                  >
                    <td className="py-2.5 text-slate-500">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className="py-2.5 text-slate-300 font-bold">{log.username || 'System'}</td>
                    <td className="py-2.5">
                      <span className="px-1.5 py-0.5 bg-bg-hover text-brand-primary border border-bg-border rounded text-[9px] font-bold">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-2.5 text-slate-400">{log.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {resetTarget && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleAdminPasswordReset}
            className="w-full max-w-sm bg-bg-card border border-bg-border shadow-2xl rounded-2xl p-6 space-y-4 text-xs"
          >
            <h3 className="font-extrabold text-white text-base">
              Reset Password for {resetTarget.username}
            </h3>
            <div>
              <label className="block text-slate-400 font-semibold mb-1">New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={resetPasswordInput}
                onChange={(e) => setResetPasswordInput(e.target.value)}
                placeholder="Minimum 6 characters"
                className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200"
              />
            </div>
            <div className="flex gap-3 pt-2">
              <button
                type="button"
                onClick={() => setResetTarget(null)}
                className="flex-1 py-2 border border-bg-border hover:bg-bg-hover rounded-xl font-bold text-slate-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={resetSaving}
                className="flex-1 py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:opacity-50 text-white font-bold rounded-xl"
              >
                {resetSaving ? 'Saving...' : 'Reset Password'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
