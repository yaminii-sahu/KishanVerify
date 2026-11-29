import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Eye,
  EyeOff,
  Globe,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  User,
} from 'lucide-react';
import { Logo } from '../components/Logo';
import { Footer } from '../components/Footer';
import { LanguagePickerModal } from '../components/LanguagePickerModal';
import { OtpInput6 } from '../components/auth/OtpInput6';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { SUPPORTED_LANGUAGES } from '../lib/languages';
import { authApi, AuthApiError, AuthSessionResponse, setAccessToken } from '../services/authApi';

/** Same-origin relative path allowlist to prevent open redirects */
export function getSafeNextUrl(nextRaw: string | null | undefined, fallback: string): string {
  if (!nextRaw) return fallback;
  const trimmed = nextRaw.trim();
  if (trimmed.startsWith('/') && !trimmed.startsWith('//') && !trimmed.startsWith('/\\')) {
    return trimmed;
  }
  return fallback;
}

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, setDemoMode } = useAuth();
  const { language, setLanguage } = useLanguage();
  const isHi = language === 'hi';
  const activeLang = SUPPORTED_LANGUAGES.find((l) => l.code === language) || SUPPORTED_LANGUAGES[0];

  const [tab, setTab] = useState<'farmer' | 'admin'>('farmer');
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [langModalOpen, setLangModalOpen] = useState(false);

  // Unverified account inline OTP recovery
  const [unverifiedInfo, setUnverifiedInfo] = useState<{
    target: string;
    targetMasked: string;
    channel: 'mobile' | 'email';
  } | null>(null);
  const [otpCode, setOtpCode] = useState('');

  // Status & errors
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [serverWaking, setServerWaking] = useState(false);
  const [lockedUntil, setLockedUntil] = useState<string | null>(null);

  const sessionExpiredReason = (location.state as any)?.sessionExpired;

  const completeSessionRedirect = (session: AuthSessionResponse) => {
    setAccessToken(session.access_token);
    setDemoMode(Boolean(session.user.is_demo));

    if (session.user.preferred_language) {
      setLanguage(session.user.preferred_language as any);
    }

    login(session.user.role, {
      id: String(session.user.id),
      name: session.user.full_name,
      full_name: session.user.full_name,
      phone: session.user.mobile || '',
      mobile: session.user.mobile,
      email: session.user.email,
      role: session.user.role,
      bank_id: session.user.bank_id,
      preferred_language: session.user.preferred_language,
      farmerId: session.user.farmer_ref || undefined,
      farmer_ref: session.user.farmer_ref,
      is_demo: session.user.is_demo,
      mobile_verified: session.user.mobile_verified,
      email_verified: session.user.email_verified,
    });

    const roleDefault =
      session.user.role === 'bank_officer' || session.user.role === 'admin' ? '/admin' : '/farmer';

    const searchParams = new URLSearchParams(location.search);
    const stateFrom = (location.state as any)?.from;
    const rawNext = stateFrom?.pathname
      ? `${stateFrom.pathname}${stateFrom.search || ''}`
      : searchParams.get('next') || searchParams.get('redirect');

    const safeTarget = getSafeNextUrl(rawNext, roleDefault);
    navigate(safeTarget, { replace: true });
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setServerWaking(false);
    setLockedUntil(null);

    if (!identifier.trim() || !password) {
      setErrorMsg(
        isHi
          ? 'कृपया मोबाइल/ईमेल और पासवर्ड दर्ज करें।'
          : 'Please enter your mobile/email and password.'
      );
      return;
    }

    setLoading(true);
    try {
      const session = await authApi.login(identifier.trim(), password, rememberMe);
      completeSessionRedirect(session);
    } catch (err) {
      if (err instanceof AuthApiError) {
        if (err.status === 0 || err.status === 502 || err.status === 503 || err.status === 504) {
          setServerWaking(true);
          setErrorMsg(
            isHi
              ? 'सर्वर शुरू हो रहा है, कृपया कुछ सेकंड प्रतीक्षा करें और पुनः प्रयास करें।'
              : 'Server is waking up, please wait a moment and try again.'
          );
        } else if (err.status === 423) {
          const until = err.detail?.locked_until;
          setLockedUntil(until ? new Date(until).toLocaleTimeString() : null);
          setErrorMsg(
            err.detail?.message ||
              (isHi
                ? 'कई गलत प्रयासों के कारण खाता अस्थायी रूप से लॉक है।'
                : 'Account is temporarily locked due to repeated failed attempts.')
          );
        } else if (err.status === 403 && err.detail?.code === 'ACCOUNT_UNVERIFIED') {
          setUnverifiedInfo({
            target: err.detail.target,
            targetMasked: err.detail.target_masked || err.detail.target,
            channel: err.detail.channel || 'mobile',
          });
          setErrorMsg(err.message);
        } else {
          setErrorMsg(err.message);
        }
      } else {
        setErrorMsg(isHi ? 'लॉगिन विफल रहा।' : 'Invalid mobile/email or password.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async (demoRole: 'farmer' | 'bank_officer' | 'admin') => {
    setErrorMsg(null);
    setServerWaking(false);
    setDemoLoading(true);
    try {
      const session = await authApi.demoLogin(demoRole);
      completeSessionRedirect(session);
    } catch (err) {
      if (err instanceof AuthApiError && (err.status === 0 || err.status >= 502)) {
        setServerWaking(true);
        setErrorMsg(
          isHi
            ? 'सर्वर शुरू हो रहा है, कृपया प्रतीक्षा करें...'
            : 'Server is waking up, please wait...'
        );
      } else {
        setErrorMsg(err instanceof Error ? err.message : 'Unable to start demo mode.');
      }
    } finally {
      setDemoLoading(false);
    }
  };

  const handleVerifyUnverifiedOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!unverifiedInfo || otpCode.length !== 6) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const session =
        unverifiedInfo.channel === 'email'
          ? await authApi.verifyEmailOtp(unverifiedInfo.target, otpCode)
          : await authApi.verifyMobileOtp(unverifiedInfo.target, otpCode);
      completeSessionRedirect(session);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Invalid verification code.');
    } finally {
      setLoading(false);
    }
  };

  const handleResendUnverifiedOtp = async () => {
    if (!unverifiedInfo) return;
    setErrorMsg(null);
    try {
      await authApi.resendOtp(unverifiedInfo.target, unverifiedInfo.channel, 'verify_mobile');
    } catch (err) {
      if (err instanceof AuthApiError) setErrorMsg(err.message);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-cream flex flex-col justify-between antialiased text-charcoal">
      {/* Top Bar */}
      <header className="w-full max-w-5xl mx-auto px-4 sm:px-6 pt-4 pb-2 flex items-center justify-between">
        <Link to="/" className="inline-flex items-center gap-2">
          <Logo variant="dark" size="sm" showTagline={false} />
        </Link>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setLangModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-cream-surface border border-warm-border text-charcoal hover:bg-tint/60 text-xs font-semibold shadow-soft transition-colors"
            aria-label="Select Language"
          >
            <Globe className="w-3.5 h-3.5 text-forest" />
            <span>{activeLang.nativeName}</span>
          </button>
          <Link
            to="/signup"
            className="px-3.5 py-1.5 rounded-full bg-olive text-white hover:bg-forest text-xs font-bold shadow-soft transition-colors"
          >
            {isHi ? 'नया खाता' : 'Sign Up'}
          </Link>
        </div>
      </header>

      <main id="main-content" className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-md bg-cream-surface rounded-3xl p-6 sm:p-8 shadow-card border border-warm-border">
          {/* Brand */}
          <div className="flex justify-center mb-6">
            <Logo variant="dark" size="md" showTagline={true} />
          </div>

          {sessionExpiredReason && (
            <div className="mb-4 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs font-medium">
              {isHi
                ? 'आपका सत्र समाप्त हो गया है। कृपया पुनः लॉगिन करें।'
                : 'Your session expired. Please log in again.'}
            </div>
          )}

          {/* Role Entry Tab Switch */}
          <div className="flex p-1 bg-cream rounded-2xl mb-5 border border-warm-border">
            <button
              type="button"
              onClick={() => {
                setTab('farmer');
                setErrorMsg(null);
                setUnverifiedInfo(null);
              }}
              className={`flex-1 py-2.5 text-xs font-bold rounded-xl transition-all flex items-center justify-center gap-2 ${
                tab === 'farmer'
                  ? 'bg-cream-surface text-charcoal shadow-soft'
                  : 'text-charcoal-muted hover:text-charcoal'
              }`}
            >
              <User className="w-4 h-4 text-forest" />
              <span>{isHi ? 'किसान लॉगिन' : 'Farmer Login'}</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setTab('admin');
                setErrorMsg(null);
                setUnverifiedInfo(null);
              }}
              className={`flex-1 py-2.5 text-xs font-bold rounded-xl transition-all flex items-center justify-center gap-2 ${
                tab === 'admin'
                  ? 'bg-cream-surface text-charcoal shadow-soft'
                  : 'text-charcoal-muted hover:text-charcoal'
              }`}
            >
              <ShieldCheck className="w-4 h-4 text-forest" />
              <span>{isHi ? 'बैंक / एडमिन' : 'Bank / Admin'}</span>
            </button>
          </div>

          {/* Try Demo Mode Card */}
          <div className="mb-5 p-3.5 rounded-2xl bg-tint border border-forest/15 space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <Sparkles className="w-4 h-4 text-forest shrink-0" />
                <div>
                  <p className="text-xs font-bold text-forest">
                    {isHi ? 'डेमो मोड आज़माएं' : 'Try Demo Mode'}
                  </p>
                  <p className="text-[11px] text-charcoal-muted">
                    {isHi ? 'केवल डेमो डेटा, वास्तविक रिकॉर्ड नहीं' : 'Demo data, not real records'}
                  </p>
                </div>
              </div>
              <button
                type="button"
                disabled={demoLoading}
                onClick={() => handleDemoLogin(tab === 'farmer' ? 'farmer' : 'bank_officer')}
                className="px-3.5 py-1.5 rounded-xl bg-olive hover:bg-forest text-white text-xs font-bold shadow-soft transition-colors disabled:opacity-60 inline-flex items-center gap-1.5"
              >
                {demoLoading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                <span>{tab === 'farmer' ? (isHi ? 'किसान डेमो' : 'Demo Farmer') : 'Demo Officer'}</span>
              </button>
            </div>
            {tab === 'admin' && (
              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={demoLoading}
                  onClick={() => handleDemoLogin('admin')}
                  className="text-[11px] font-semibold text-forest hover:underline"
                >
                  {isHi ? 'सिस्टम एडमिन डेमो खोलें →' : 'Try Demo System Admin →'}
                </button>
              </div>
            )}
          </div>

          {/* Error / Server Waking Alert */}
          {errorMsg && (
            <div
              role="alert"
              aria-live="polite"
              className={`mb-4 p-3.5 rounded-2xl border text-xs font-medium space-y-2 ${
                serverWaking
                  ? 'bg-amber-50 border-amber-200 text-amber-900'
                  : 'bg-red-50 border-red-200 text-red-800'
              }`}
            >
              <div className="flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <div>
                  <p>{errorMsg}</p>
                  {lockedUntil && (
                    <p className="mt-1 text-[11px] font-bold">
                      {isHi ? `अनलॉक समय: ${lockedUntil}` : `Unlocks at: ${lockedUntil}`}
                    </p>
                  )}
                </div>
              </div>
              {serverWaking && (
                <button
                  type="button"
                  onClick={handleLogin as any}
                  className="inline-flex items-center gap-1 font-bold underline"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>{isHi ? 'पुनः प्रयास करें' : 'Retry now'}</span>
                </button>
              )}
            </div>
          )}

          {/* Unverified Account Recovery */}
          {unverifiedInfo ? (
            <form onSubmit={handleVerifyUnverifiedOtp} className="space-y-4">
              <p className="text-xs text-charcoal-muted text-center">
                {isHi
                  ? `${unverifiedInfo.targetMasked} पर भेजा गया 6 अंकों का कोड दर्ज करें`
                  : `Enter the 6-digit code for ${unverifiedInfo.targetMasked}`}
              </p>
              <OtpInput6 value={otpCode} onChange={setOtpCode} disabled={loading} />
              <div className="flex items-center justify-between text-xs">
                <button
                  type="button"
                  onClick={() => setUnverifiedInfo(null)}
                  className="text-charcoal-muted hover:text-charcoal font-semibold"
                >
                  {isHi ? 'वापस जाएं' : 'Back to login'}
                </button>
                <button
                  type="button"
                  onClick={handleResendUnverifiedOtp}
                  className="font-bold text-forest hover:underline"
                >
                  {isHi ? 'OTP पुनः भेजें' : 'Resend OTP'}
                </button>
              </div>
              <button
                type="submit"
                disabled={loading || otpCode.length !== 6}
                className="w-full h-[48px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 disabled:opacity-60"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>{isHi ? 'सत्यापित करें' : 'Verify & Sign In'}</span>}
              </button>
            </form>
          ) : (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label htmlFor="login-identifier" className="block text-xs font-bold text-charcoal mb-1.5">
                  {tab === 'farmer'
                    ? isHi
                      ? 'मोबाइल नंबर या ईमेल'
                      : 'Mobile Number or Email'
                    : isHi
                    ? 'अधिकारी / एडमिन ईमेल'
                    : 'Officer / Admin Email'}
                </label>
                <input
                  id="login-identifier"
                  type={tab === 'admin' ? 'email' : 'text'}
                  autoComplete="username"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder={tab === 'farmer' ? '+919876543210 or email' : 'officer.durg@sbi.co.in'}
                  className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label htmlFor="login-password" className="block text-xs font-bold text-charcoal">
                    {isHi ? 'पासवर्ड' : 'Password'}
                  </label>
                  <Link to="/forgot-password" className="text-[11px] font-bold text-forest hover:underline">
                    {isHi ? 'पासवर्ड भूल गए?' : 'Forgot password?'}
                  </Link>
                </div>
                <div className="relative">
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-4 pr-11 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute inset-y-0 right-0 px-3 flex items-center text-charcoal-muted hover:text-charcoal"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <label className="flex items-center gap-2 text-xs text-charcoal cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="w-4 h-4 rounded border-warm-border text-olive focus:ring-olive"
                />
                <span>{isHi ? 'मुझे याद रखें (30 दिन)' : 'Remember me (30 days)'}</span>
              </label>

              <button
                type="submit"
                disabled={loading}
                className="w-full h-[52px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
              >
                {loading ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <>
                    <span>
                      {tab === 'farmer'
                        ? isHi
                          ? 'किसान पोर्टल में लॉगिन करें'
                          : 'Sign In to Farmer Portal'
                        : isHi
                        ? 'बैंक / एडमिन कंसोल में लॉगिन करें'
                        : 'Sign In to Bank / Admin Console'}
                    </span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </form>
          )}

          {/* Sign up prompt */}
          {tab === 'farmer' && (
            <div className="mt-5 pt-4 border-t border-warm-border text-center text-xs text-charcoal-muted">
              {isHi ? 'नए किसान हैं? ' : 'New to KisanVerify? '}
              <Link to="/signup" className="font-bold text-forest hover:underline">
                {isHi ? 'खाता बनाएं' : 'Create Farmer Account'}
              </Link>
            </div>
          )}
        </div>
      </main>

      <Footer />
      <LanguagePickerModal isOpen={langModalOpen} onClose={() => setLangModalOpen(false)} />
    </div>
  );
};
