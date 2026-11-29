import React, { useEffect, useState } from 'react';
import { Copy, Check, Loader2, ShieldPlus, Trash2, UserPlus } from 'lucide-react';
import { authApi, AuthApiError, InviteDTO } from '../../services/authApi';

const BANKS = [
  'State Bank of India',
  'Chhattisgarh Rajya Gramin Bank',
  'District Central Coop Bank',
];

export const AdminInvitesPanel: React.FC = () => {
  const [invites, setInvites] = useState<InviteDTO[]>([]);
  const [loading, setLoading] = useState(false);

  const [email, setEmail] = useState('');
  const [role, setRole] = useState<'bank_officer' | 'admin'>('bank_officer');
  const [bankId, setBankId] = useState(BANKS[0]);
  const [creating, setCreating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [createdLink, setCreatedLink] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const loadInvites = async () => {
    setLoading(true);
    try {
      const res = await authApi.listInvites();
      setInvites(res.invites || []);
    } catch {
      setInvites([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInvites();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setCreatedLink(null);
    if (!email.trim() || !email.includes('@')) {
      setErrorMsg('Please enter a valid institutional email.');
      return;
    }

    setCreating(true);
    try {
      const res = await authApi.createInvite(
        email.trim(),
        role,
        role === 'bank_officer' ? bankId : undefined
      );
      const origin = typeof window !== 'undefined' ? window.location.origin : '';
      setCreatedLink(`${origin}/accept-invite?token=${res.invite_token}`);
      setEmail('');
      await loadInvites();
    } catch (err) {
      setErrorMsg(err instanceof AuthApiError ? err.message : 'Unable to create invite.');
    } finally {
      setCreating(false);
    }
  };

  const handleRevoke = async (inviteId: string) => {
    try {
      await authApi.revokeInvite(inviteId);
      await loadInvites();
    } catch {
      // ignore
    }
  };

  const copyLink = async () => {
    if (!createdLink) return;
    try {
      await navigator.clipboard.writeText(createdLink);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore
    }
  };

  return (
    <div className="bg-cream-surface rounded-2xl p-6 border border-warm-border shadow-soft space-y-5">
      <div className="flex items-center gap-2.5">
        <UserPlus className="w-5 h-5 text-forest" />
        <div>
          <h3 className="text-base font-bold text-charcoal">Bank Officer & Admin Invitations</h3>
          <p className="text-xs text-charcoal-muted">
            Single-use, role-bound invite links expiring in 48 hours. Bank officers only see their assigned bank.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium">
          {errorMsg}
        </div>
      )}

      {createdLink && (
        <div className="p-3.5 rounded-xl bg-tint/70 border border-forest/20 space-y-2">
          <p className="text-xs font-bold text-forest">
            Invite created! Share this single-use link (shown once):
          </p>
          <div className="flex items-center gap-2">
            <input
              type="text"
              readOnly
              value={createdLink}
              className="flex-1 px-3 py-1.5 bg-white rounded-lg border border-warm-border text-[11px] font-mono"
            />
            <button
              type="button"
              onClick={copyLink}
              className="px-3 py-1.5 rounded-lg bg-olive text-white text-xs font-bold inline-flex items-center gap-1"
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        </div>
      )}

      <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
        <div className="sm:col-span-2">
          <label className="block text-xs font-bold text-charcoal mb-1">Officer Email *</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="officer@bank.co.in"
            className="w-full px-3.5 py-2.5 bg-cream rounded-xl border border-warm-border text-xs"
          />
        </div>

        <div>
          <label className="block text-xs font-bold text-charcoal mb-1">Role</label>
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as 'bank_officer' | 'admin')}
            className="w-full px-3 py-2.5 bg-cream rounded-xl border border-warm-border text-xs"
          >
            <option value="bank_officer">Bank Officer</option>
            <option value="admin">System Admin</option>
          </select>
        </div>

        {role === 'bank_officer' ? (
          <div>
            <label className="block text-xs font-bold text-charcoal mb-1">Assigned Bank</label>
            <select
              value={bankId}
              onChange={(e) => setBankId(e.target.value)}
              className="w-full px-3 py-2.5 bg-cream rounded-xl border border-warm-border text-xs"
            >
              {BANKS.map((b) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div className="text-[11px] text-charcoal-muted pb-2">Full platform access</div>
        )}

        <div className="sm:col-span-4">
          <button
            type="submit"
            disabled={creating}
            className="px-5 py-2.5 rounded-xl bg-olive hover:bg-forest text-white text-xs font-bold shadow-soft inline-flex items-center gap-2 disabled:opacity-60"
          >
            {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldPlus className="w-4 h-4" />}
            <span>Generate Invite Link</span>
          </button>
        </div>
      </form>

      {/* Invites Table */}
      <div className="border-t border-warm-border pt-4">
        <h4 className="text-xs font-bold text-charcoal mb-2.5">Recent Invitations</h4>
        {loading ? (
          <p className="text-xs text-charcoal-muted">Loading invites...</p>
        ) : invites.length === 0 ? (
          <p className="text-xs text-charcoal-muted">No invitations created yet.</p>
        ) : (
          <div className="space-y-2">
            {invites.map((inv) => (
              <div
                key={inv.invite_id}
                className="p-3 rounded-xl bg-cream border border-warm-border flex flex-wrap items-center justify-between gap-2 text-xs"
              >
                <div>
                  <span className="font-bold text-charcoal">{inv.email}</span>
                  <span className="ml-2 px-2 py-0.5 rounded-full bg-tint text-forest text-[10px] font-bold">
                    {inv.role}
                  </span>
                  {inv.bank_id && (
                    <span className="ml-2 text-[11px] text-charcoal-muted">• {inv.bank_id}</span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                      inv.status === 'pending'
                        ? 'bg-amber-100 text-amber-800'
                        : inv.status === 'accepted'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-gray-100 text-gray-600'
                    }`}
                  >
                    {inv.status}
                  </span>
                  {inv.status === 'pending' && (
                    <button
                      type="button"
                      onClick={() => handleRevoke(inv.invite_id)}
                      className="p-1.5 rounded-lg text-red-600 hover:bg-red-50"
                      title="Revoke invite"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
