import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, Loader2, ShieldCheck } from 'lucide-react';
import { Logo } from '../components/Logo';
import { Footer } from '../components/Footer';
import { PasswordStrengthMeter } from '../components/auth/PasswordStrengthMeter';
import { useAuth } from '../context/AuthContext';
import { authApi, AuthApiError, setAccessToken } from '../services/authApi';

export const AcceptInvitePage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login, setDemoMode } = useAuth();

  const [token, setToken] = useState(searchParams.get('token') || '');
  const [fullName, setFullName] = useState('');
  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleAccept = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (!token.trim()) {
      setErrorMsg('Invite token is missing.');
      return;
    }
    if (fullName.trim().length < 2) {
      setErrorMsg('Please enter your full name.');
      return;
    }
    if (password.length < 8) {
      setErrorMsg('Password must be at least 8 characters.');
      return;
    }
    if (password !== confirmPassword) {
      setErrorMsg('Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      const session = await authApi.acceptInvite({
        token: token.trim(),
        full_name: fullName.trim(),
        mobile: mobile.trim() || undefined,
        password,
      });
      setAccessToken(session.access_token);
      setDemoMode(false);
      login(session.user.role, {
        id: String(session.user.id),
        name: session.user.full_name,
        full_name: session.user.full_name,
        phone: session.user.mobile || '',
        email: session.user.email,
        role: session.user.role,
        bank_id: session.user.bank_id,
        is_demo: false,
      });
      navigate('/admin', { replace: true });
    } catch (err) {
      setErrorMsg(err instanceof AuthApiError ? err.message : 'Unable to accept invite.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-cream flex flex-col justify-between antialiased text-charcoal">
      <header className="w-full max-w-5xl mx-auto px-4 sm:px-6 pt-4 pb-2 flex items-center justify-between">
        <Link to="/">
          <Logo variant="dark" size="sm" showTagline={false} />
        </Link>
        <Link to="/login" className="text-xs font-bold text-forest hover:underline">
          Back to Login
        </Link>
      </header>

      <main id="main-content" className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-md bg-cream-surface rounded-3xl p-6 sm:p-8 shadow-card border border-warm-border">
          <div className="w-12 h-12 rounded-2xl bg-tint text-forest flex items-center justify-center mb-4">
            <ShieldCheck className="w-6 h-6" />
          </div>

          <h1 className="text-xl font-bold text-charcoal">Accept Bank / Admin Invitation</h1>
          <p className="text-xs text-charcoal-muted mt-1">
            Set up your password to activate your role-bound institutional account.
          </p>

          {errorMsg && (
            <div role="alert" className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleAccept} className="mt-5 space-y-4">
            {!searchParams.get('token') && (
              <div>
                <label className="block text-xs font-bold text-charcoal mb-1.5">Invite Token</label>
                <input
                  type="text"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder="Paste invite token"
                  className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">Full Name *</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Anjali Verma"
                className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">Mobile (Optional)</label>
              <input
                type="tel"
                value={mobile}
                onChange={(e) => setMobile(e.target.value)}
                placeholder="+919876543210"
                className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">Password *</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-4 pr-11 py-3 bg-cream rounded-xl border border-warm-border text-sm"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 px-3 flex items-center text-charcoal-muted"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <PasswordStrengthMeter password={password} />
            </div>

            <div>
              <label className="block text-xs font-bold text-charcoal mb-1.5">Confirm Password *</label>
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full h-[48px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <span>Activate Account</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>
        </div>
      </main>

      <Footer />
    </div>
  );
};
