import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, CheckCircle2, Eye, EyeOff, KeyRound, Loader2 } from 'lucide-react';
import { Logo } from '../components/Logo';
import { Footer } from '../components/Footer';
import { OtpInput6 } from '../components/auth/OtpInput6';
import { PasswordStrengthMeter } from '../components/auth/PasswordStrengthMeter';
import { useLanguage } from '../context/LanguageContext';
import { authApi, AuthApiError } from '../services/authApi';

export const ForgotPasswordPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const tokenFromUrl = searchParams.get('token') || '';
  const { language } = useLanguage();
  const isHi = language === 'hi';

  const [step, setStep] = useState<'request' | 'reset' | 'done'>(tokenFromUrl ? 'reset' : 'request');
  const [identifier, setIdentifier] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [resetToken, setResetToken] = useState(tokenFromUrl);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);

    if (!identifier.trim()) {
      setErrorMsg(isHi ? 'कृपया मोबाइल नंबर या ईमेल दर्ज करें।' : 'Please enter your mobile number or email.');
      return;
    }

    setLoading(true);
    try {
      const res = await authApi.forgotPassword(identifier.trim());
      setInfoMsg(
        isHi
          ? 'यदि यह खाता मौजूद है, तो हमने एक सत्यापन कोड / रीसेट लिंक भेजा है।'
          : res.message || "If an account exists, we've sent a verification code or reset link."
      );
      setStep('reset');
    } catch (err) {
      setErrorMsg(err instanceof AuthApiError ? err.message : 'Unable to process request.');
    } finally {
      setLoading(false);
    }
  };

  const handleResetSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (!resetToken && otpCode.trim().length !== 6) {
      setErrorMsg(isHi ? 'कृपया 6 अंकों का OTP कोड दर्ज करें।' : 'Please enter the 6-digit OTP code.');
      return;
    }
    if (newPassword.length < 8) {
      setErrorMsg(isHi ? 'पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।' : 'Password must be at least 8 characters long.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorMsg(isHi ? 'पासवर्ड मेल नहीं खाते।' : 'Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      await authApi.resetPassword({
        identifier: identifier.trim() || undefined,
        otp_code: resetToken ? undefined : otpCode.trim(),
        reset_token: resetToken || undefined,
        new_password: newPassword,
      });
      setStep('done');
    } catch (err) {
      setErrorMsg(err instanceof AuthApiError ? err.message : 'Unable to reset password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-cream flex flex-col justify-between antialiased text-charcoal">
      <header className="w-full max-w-5xl mx-auto px-4 sm:px-6 pt-4 pb-2 flex items-center justify-between">
        <Link to="/" className="inline-flex items-center gap-2">
          <Logo variant="dark" size="sm" showTagline={false} />
        </Link>
        <Link to="/login" className="text-xs font-bold text-forest hover:underline">
          {isHi ? 'लॉगिन पर वापस जाएं' : 'Back to Login'}
        </Link>
      </header>

      <main id="main-content" className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-md bg-cream-surface rounded-3xl p-6 sm:p-8 shadow-card border border-warm-border">
          <div className="w-12 h-12 rounded-2xl bg-tint text-forest flex items-center justify-center mb-4">
            <KeyRound className="w-6 h-6" />
          </div>

          <h1 className="text-xl font-bold text-charcoal">
            {step === 'request' && (isHi ? 'पासवर्ड रीसेट करें' : 'Reset Your Password')}
            {step === 'reset' && (isHi ? 'नया पासवर्ड सेट करें' : 'Set a New Password')}
            {step === 'done' && (isHi ? 'पासवर्ड बदल गया' : 'Password Updated')}
          </h1>

          {infoMsg && (
            <div className="mt-4 p-3 rounded-xl bg-tint border border-forest/15 text-forest text-xs font-medium">
              {infoMsg}
            </div>
          )}

          {errorMsg && (
            <div role="alert" aria-live="polite" className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium">
              {errorMsg}
            </div>
          )}

          {step === 'request' && (
            <form onSubmit={handleRequestReset} className="mt-5 space-y-4">
              <p className="text-xs text-charcoal-muted">
                {isHi
                  ? 'अपना पंजीकृत मोबाइल नंबर या ईमेल दर्ज करें। यदि खाता मौजूद है, तो हम रीसेट कोड भेजेंगे।'
                  : 'Enter your registered mobile number or email. If an account exists, we will send a reset code.'}
              </p>
              <div>
                <label htmlFor="forgot-ident" className="block text-xs font-bold text-charcoal mb-1.5">
                  {isHi ? 'मोबाइल नंबर या ईमेल' : 'Mobile Number or Email'}
                </label>
                <input
                  id="forgot-ident"
                  type="text"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="+919876543210 or email"
                  className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full h-[48px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 disabled:opacity-60"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>{isHi ? 'रीसेट कोड भेजें' : 'Send Reset Code'}</span>}
              </button>
            </form>
          )}

          {step === 'reset' && (
            <form onSubmit={handleResetSubmit} className="mt-5 space-y-4">
              {!resetToken && (
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-2 text-center">
                    {isHi ? '6 अंकों का कोड दर्ज करें' : 'Enter 6-digit code'}
                  </label>
                  <OtpInput6 value={otpCode} onChange={setOtpCode} disabled={loading} />
                </div>
              )}

              <div>
                <label htmlFor="reset-new-pw" className="block text-xs font-bold text-charcoal mb-1.5">
                  {isHi ? 'नया पासवर्ड' : 'New Password'}
                </label>
                <div className="relative">
                  <input
                    id="reset-new-pw"
                    type={showPassword ? 'text' : 'password'}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-4 pr-11 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 px-3 flex items-center text-charcoal-muted"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                <PasswordStrengthMeter password={newPassword} />
              </div>

              <div>
                <label htmlFor="reset-confirm-pw" className="block text-xs font-bold text-charcoal mb-1.5">
                  {isHi ? 'नए पासवर्ड की पुष्टि करें' : 'Confirm New Password'}
                </label>
                <input
                  id="reset-confirm-pw"
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                />
              </div>

              <div className="flex items-center justify-between text-xs pt-1">
                <button
                  type="button"
                  onClick={() => {
                    setStep('request');
                    setResetToken('');
                    setErrorMsg(null);
                  }}
                  className="inline-flex items-center gap-1 text-charcoal-muted hover:text-charcoal font-semibold"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>{isHi ? 'पीछे जाएं' : 'Back'}</span>
                </button>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full h-[48px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 disabled:opacity-60"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>{isHi ? 'पासवर्ड अपडेट करें' : 'Update Password'}</span>}
              </button>
            </form>
          )}

          {step === 'done' && (
            <div className="mt-5 space-y-4">
              <div className="p-4 rounded-2xl bg-tint/60 border border-forest/15 flex items-center gap-3 text-xs text-forest font-semibold">
                <CheckCircle2 className="w-5 h-5 shrink-0" />
                <span>
                  {isHi
                    ? 'आपका पासवर्ड सफलतापूर्वक बदल दिया गया है और सभी पुराने सत्र लॉगआउट कर दिए गए हैं।'
                    : 'Your password has been updated and all prior sessions have been logged out.'}
                </span>
              </div>
              <button
                type="button"
                onClick={() => navigate('/login', { replace: true })}
                className="w-full h-[48px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2"
              >
                <span>{isHi ? 'नए पासवर्ड से लॉगिन करें' : 'Log In with New Password'}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
};
