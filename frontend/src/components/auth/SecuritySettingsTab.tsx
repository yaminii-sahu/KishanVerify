import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  KeyRound,
  Laptop,
  Loader2,
  LogOut,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { PasswordStrengthMeter } from './PasswordStrengthMeter';
import { authApi, AuthApiError, SessionInfoDTO, setAccessToken } from '../../services/authApi';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';

export const SecuritySettingsTab: React.FC = () => {
  const navigate = useNavigate();
  const { user, isDemoMode, logout } = useAuth();
  const { language } = useLanguage();
  const isHi = language === 'hi';

  // Change password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwLoading, setPwLoading] = useState(false);
  const [pwMsg, setPwMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  // Sessions state
  const [sessions, setSessions] = useState<SessionInfoDTO[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [revokingOthers, setRevokingOthers] = useState(false);

  // Account deletion state
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const loadSessions = async () => {
    setSessionsLoading(true);
    try {
      const res = await authApi.listSessions();
      setSessions(res.sessions || []);
    } catch {
      setSessions([]);
    } finally {
      setSessionsLoading(false);
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    if (newPassword.length < 8) {
      setPwMsg({
        type: 'err',
        text: isHi ? 'नया पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।' : 'New password must be at least 8 characters.',
      });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwMsg({
        type: 'err',
        text: isHi ? 'नए पासवर्ड मेल नहीं खाते।' : 'New passwords do not match.',
      });
      return;
    }

    setPwLoading(true);
    try {
      const res = await authApi.changePassword(currentPassword, newPassword);
      setPwMsg({ type: 'ok', text: res.message });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      await loadSessions();
    } catch (err) {
      setPwMsg({
        type: 'err',
        text: err instanceof AuthApiError ? err.message : 'Unable to change password.',
      });
    } finally {
      setPwLoading(false);
    }
  };

  const handleRevokeOthers = async () => {
    setRevokingOthers(true);
    try {
      await authApi.revokeOtherSessions();
      await loadSessions();
    } catch {
      // handled gracefully
    } finally {
      setRevokingOthers(false);
    }
  };

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeleteError(null);
    if (!deletePassword) {
      setDeleteError(isHi ? 'पुष्टि के लिए पासवर्ड दर्ज करें।' : 'Please enter your password to confirm.');
      return;
    }
    setDeleteLoading(true);
    try {
      await authApi.deleteAccount(deletePassword);
      setAccessToken(null);
      logout();
      navigate('/', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof AuthApiError ? err.message : 'Unable to delete account.');
    } finally {
      setDeleteLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Change Password */}
      <div className="bg-cream-surface rounded-2xl p-5 sm:p-6 border border-warm-border shadow-soft">
        <div className="flex items-center gap-2.5 mb-4">
          <KeyRound className="w-5 h-5 text-forest" />
          <h3 className="text-base font-bold text-charcoal">
            {isHi ? 'पासवर्ड बदलें' : 'Change Password'}
          </h3>
        </div>

        {isDemoMode || user?.is_demo ? (
          <div className="p-3.5 rounded-xl bg-tint/60 border border-forest/15 text-xs text-forest font-medium">
            {isHi
              ? 'डेमो मोड खातों का पासवर्ड बदला नहीं जा सकता। पूर्ण सुरक्षा सुविधाओं के लिए अपना किसान खाता बनाएं।'
              : 'Demo account passwords cannot be modified. Sign up with your own account to manage passwords.'}
          </div>
        ) : (
          <form onSubmit={handleChangePassword} className="space-y-4 max-w-md">
            {pwMsg && (
              <div
                role="alert"
                className={`p-3 rounded-xl text-xs font-medium border ${
                  pwMsg.type === 'ok'
                    ? 'bg-tint/60 border-forest/20 text-forest'
                    : 'bg-red-50 border-red-200 text-red-800'
                }`}
              >
                {pwMsg.text}
              </div>
            )}

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">
                {isHi ? 'वर्तमान पासवर्ड' : 'Current Password'}
              </label>
              <input
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full px-4 py-2.5 bg-cream rounded-xl border border-warm-border text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">
                {isHi ? 'नया पासवर्ड' : 'New Password'}
              </label>
              <input
                type="password"
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full px-4 py-2.5 bg-cream rounded-xl border border-warm-border text-sm"
              />
              <PasswordStrengthMeter password={newPassword} />
            </div>

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">
                {isHi ? 'नए पासवर्ड की पुष्टि करें' : 'Confirm New Password'}
              </label>
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full px-4 py-2.5 bg-cream rounded-xl border border-warm-border text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={pwLoading}
              className="px-5 py-2.5 rounded-xl bg-olive hover:bg-forest text-white text-xs font-bold shadow-soft transition-colors disabled:opacity-60 inline-flex items-center gap-2"
            >
              {pwLoading && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>{isHi ? 'पासवर्ड अपडेट करें' : 'Update Password'}</span>
            </button>
          </form>
        )}
      </div>

      {/* 2. Active Sessions / Devices */}
      <div className="bg-cream-surface rounded-2xl p-5 sm:p-6 border border-warm-border shadow-soft">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <Laptop className="w-5 h-5 text-forest" />
            <div>
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'सक्रिय सत्र और डिवाइस' : 'Active Sessions & Devices'}
              </h3>
              <p className="text-xs text-charcoal-muted">
                {isHi
                  ? 'आपके खाते में लॉगिन किए गए सक्रिय डिवाइस'
                  : 'Devices currently holding an active session for your account'}
              </p>
            </div>
          </div>

          {sessions.length > 1 && (
            <button
              type="button"
              disabled={revokingOthers}
              onClick={handleRevokeOthers}
              className="px-3.5 py-2 rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 text-xs font-bold inline-flex items-center gap-1.5 transition-colors disabled:opacity-60"
            >
              {revokingOthers ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <LogOut className="w-3.5 h-3.5" />}
              <span>{isHi ? 'अन्य सभी डिवाइस से लॉगआउट करें' : 'Log out other devices'}</span>
            </button>
          )}
        </div>

        {sessionsLoading ? (
          <div className="py-4 text-xs text-charcoal-muted flex items-center gap-2">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>{isHi ? 'सत्र लोड हो रहे हैं...' : 'Loading sessions...'}</span>
          </div>
        ) : sessions.length === 0 ? (
          <p className="text-xs text-charcoal-muted">
            {isHi ? 'कोई सक्रिय सत्र रिकॉर्ड नहीं मिला।' : 'No active sessions found.'}
          </p>
        ) : (
          <div className="space-y-2.5">
            {sessions.map((s) => (
              <div
                key={s.session_id}
                className="p-3.5 rounded-xl bg-cream border border-warm-border flex items-center justify-between gap-3 text-xs"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 font-bold text-charcoal">
                    <span className="truncate max-w-[260px] sm:max-w-md">{s.user_agent}</span>
                    {s.is_current && (
                      <span className="px-2 py-0.5 rounded-full bg-tint text-forest text-[10px] font-bold shrink-0">
                        {isHi ? 'वर्तमान डिवाइस' : 'Current Device'}
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-charcoal-muted mt-0.5">
                    IP: {s.ip_address} • {s.remember_me ? '30d' : '7d'}
                  </p>
                </div>
                <ShieldCheck className="w-4 h-4 text-forest shrink-0" />
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 3. Delete Account & Data */}
      <div className="bg-red-50/60 rounded-2xl p-5 sm:p-6 border border-red-200">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-red-700 shrink-0 mt-0.5" />
          <div className="flex-1 space-y-2">
            <h3 className="text-base font-bold text-red-900">
              {isHi ? 'मेरा खाता और डेटा हटाएं' : 'Delete my account and data'}
            </h3>
            <p className="text-xs text-red-800/90 leading-relaxed">
              {isHi
                ? 'गोपनीयता नीति के अनुसार, यह आपके व्यक्तिगत प्रोफ़ाइल, भूमि विवरण, दस्तावेज़ वॉल्ट और सत्रों को स्थायी रूप से हटा देगा। इसे पूर्ववत नहीं किया जा सकता।'
                : 'Per our Privacy Policy, this permanently removes your personal profile, land & bank records, uploaded documents, and active sessions. This action cannot be undone.'}
            </p>

            {isDemoMode || user?.is_demo ? (
              <p className="text-xs font-semibold text-red-700">
                {isHi ? 'डेमो खातों को हटाया नहीं जा सकता।' : 'Demo accounts cannot be deleted.'}
              </p>
            ) : !deleteConfirmOpen ? (
              <button
                type="button"
                onClick={() => setDeleteConfirmOpen(true)}
                className="mt-2 px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold inline-flex items-center gap-1.5 transition-colors"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>{isHi ? 'खाता स्थायी रूप से हटाएं' : 'Delete my account and data'}</span>
              </button>
            ) : (
              <form onSubmit={handleDeleteAccount} className="mt-3 p-4 rounded-xl bg-white border border-red-200 space-y-3 max-w-md">
                {deleteError && (
                  <p className="text-xs font-semibold text-red-700">{deleteError}</p>
                )}
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'पुष्टि के लिए अपना पासवर्ड दर्ज करें:' : 'Enter your password to confirm deletion:'}
                  </label>
                  <input
                    type="password"
                    required
                    value={deletePassword}
                    onChange={(e) => setDeletePassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full px-3 py-2 bg-cream rounded-lg border border-warm-border text-sm"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="submit"
                    disabled={deleteLoading}
                    className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-xs font-bold inline-flex items-center gap-1.5 disabled:opacity-60"
                  >
                    {deleteLoading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                    <span>{isHi ? 'स्थायी रूप से हटाएं' : 'Confirm Delete'}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setDeleteConfirmOpen(false);
                      setDeletePassword('');
                      setDeleteError(null);
                    }}
                    className="px-3 py-2 rounded-lg bg-cream text-charcoal text-xs font-semibold border border-warm-border"
                  >
                    {isHi ? 'रद्द करें' : 'Cancel'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
