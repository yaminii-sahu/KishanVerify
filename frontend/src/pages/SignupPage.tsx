import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  Globe,
  Info,
  Loader2,
  MapPin,
  ShieldCheck,
  Sprout,
} from 'lucide-react';
import { Logo } from '../components/Logo';
import { Footer } from '../components/Footer';
import { LanguagePickerModal } from '../components/LanguagePickerModal';
import { useLanguage } from '../context/LanguageContext';
import { SUPPORTED_LANGUAGES } from '../lib/languages';
import { OtpInput6 } from '../components/auth/OtpInput6';
import { PasswordStrengthMeter } from '../components/auth/PasswordStrengthMeter';
import { authApi, AuthApiError, setAccessToken } from '../services/authApi';
import tractorFieldImg from '../assets/illustrations/tractor-field.svg';

type SignupStep = 'details' | 'otp' | 'success';

const STATES_LIST = [
  'Chhattisgarh',
  'Madhya Pradesh',
  'Maharashtra',
  'Uttar Pradesh',
  'Bihar',
  'Odisha',
  'Punjab',
  'Haryana',
  'Rajasthan',
  'Gujarat',
  'Karnataka',
  'Andhra Pradesh',
  'Telangana',
  'Tamil Nadu',
  'West Bengal',
];

export const SignupPage: React.FC = () => {
  const navigate = useNavigate();
  const { language, setLanguage } = useLanguage();
  const isHi = language === 'hi';
  const activeLang = SUPPORTED_LANGUAGES.find((l) => l.code === language) || SUPPORTED_LANGUAGES[0];

  const [step, setStep] = useState<SignupStep>('details');
  const [langModalOpen, setLangModalOpen] = useState(false);

  // Form fields
  const [fullName, setFullName] = useState('');
  const [mobile, setMobile] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [stateVal, setStateVal] = useState('Chhattisgarh');
  const [districtVal, setDistrictVal] = useState('Durg');
  const [prefLang, setPrefLang] = useState<string>(language || 'hi');
  const [acceptedTerms, setAcceptedTerms] = useState(false);

  // OTP state
  const [otpCode, setOtpCode] = useState('');
  const [otpChannel, setOtpChannel] = useState<'mobile' | 'email'>('mobile');
  const [targetMasked, setTargetMasked] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);

  // UI state
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [alreadyRegistered, setAlreadyRegistered] = useState(false);

  useEffect(() => {
    if (resendCooldown <= 0) return;
    const timer = setInterval(() => {
      setResendCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [resendCooldown]);

  const cleanMobileDigits = mobile.replace(/\D/g, '').slice(-10);
  const isMobileValid = /^[6-9]\d{9}$/.test(cleanMobileDigits);

  const handleDetailsSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setAlreadyRegistered(false);

    if (fullName.trim().length < 2) {
      setErrorMsg(isHi ? 'कृपया अपना पूरा नाम दर्ज करें।' : 'Please enter your full name.');
      return;
    }
    if (!isMobileValid) {
      setErrorMsg(
        isHi
          ? 'कृपया 10 अंकों का मान्य भारतीय मोबाइल नंबर दर्ज करें।'
          : 'Please enter a valid 10-digit Indian mobile number.'
      );
      return;
    }
    if (email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setErrorMsg(isHi ? 'कृपया मान्य ईमेल पता दर्ज करें।' : 'Please enter a valid email address.');
      return;
    }
    if (password.length < 8) {
      setErrorMsg(
        isHi ? 'पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।' : 'Password must be at least 8 characters long.'
      );
      return;
    }
    if (password !== confirmPassword) {
      setErrorMsg(isHi ? 'दोनों पासवर्ड मेल नहीं खाते।' : 'Passwords do not match.');
      return;
    }
    if (!acceptedTerms) {
      setErrorMsg(
        isHi
          ? 'कृपया नियम एवं शर्तें और गोपनीयता नीति स्वीकार करें।'
          : 'Please agree to the Terms & Conditions and Privacy Policy.'
      );
      return;
    }

    setLoading(true);
    try {
      const res = await authApi.signup({
        full_name: fullName.trim(),
        mobile: `+91${cleanMobileDigits}`,
        email: email.trim() || undefined,
        password,
        preferred_language: prefLang,
        state: stateVal.trim() || undefined,
        district: districtVal.trim() || undefined,
        accepted_terms: true,
      });
      setOtpChannel(res.channel);
      setTargetMasked(res.target_masked);
      setResendCooldown(30);
      setStep('otp');
    } catch (err) {
      if (err instanceof AuthApiError) {
        if (err.status === 409) {
          setAlreadyRegistered(true);
        }
        setErrorMsg(err.message);
      } else {
        setErrorMsg(isHi ? 'साइन-अप में त्रुटि हुई।' : 'Unable to create account. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (otpCode.trim().length !== 6) {
      setErrorMsg(isHi ? 'कृपया 6 अंकों का सत्यापन कोड दर्ज करें।' : 'Please enter the 6-digit verification code.');
      return;
    }

    setLoading(true);
    try {
      const target = otpChannel === 'email' && email.trim() ? email.trim() : `+91${cleanMobileDigits}`;
      const session =
        otpChannel === 'email'
          ? await authApi.verifyEmailOtp(target, otpCode.trim())
          : await authApi.verifyMobileOtp(target, otpCode.trim());
      setAccessToken(session.access_token);
      if (prefLang) {
        setLanguage(prefLang as any);
      }
      setStep('success');
    } catch (err) {
      if (err instanceof AuthApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg(isHi ? 'सत्यापन कोड मान्य नहीं है।' : 'Verification failed. Please check the code.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleResendOtp = async () => {
    if (resendCooldown > 0) return;
    setErrorMsg(null);
    try {
      const target = otpChannel === 'email' && email.trim() ? email.trim() : `+91${cleanMobileDigits}`;
      await authApi.resendOtp(target, otpChannel, 'verify_mobile');
      setResendCooldown(30);
    } catch (err) {
      if (err instanceof AuthApiError) {
        setErrorMsg(err.message);
      }
    }
  };

  return (
    <div className="min-h-[100dvh] bg-cream flex flex-col justify-between antialiased text-charcoal">
      {/* Top Bar */}
      <header className="w-full max-w-6xl mx-auto px-4 sm:px-6 pt-4 pb-2 flex items-center justify-between">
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
            to="/login"
            className="px-3.5 py-1.5 rounded-full bg-olive/10 text-forest hover:bg-olive/20 text-xs font-bold transition-colors"
          >
            {isHi ? 'लॉगिन' : 'Log In'}
          </Link>
        </div>
      </header>

      {/* Main Split Container */}
      <main id="main-content" className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-5xl bg-cream-surface rounded-3xl shadow-card border border-warm-border overflow-hidden grid grid-cols-1 lg:grid-cols-12">
          {/* Desktop Left Illustration Panel */}
          <div className="hidden lg:flex lg:col-span-5 bg-forest text-white p-8 flex-col justify-between relative overflow-hidden">
            <div>
              <Logo variant="mono-white" size="md" showTagline={true} />
              <h1 className="mt-8 text-2xl font-bold leading-snug">
                {isHi
                  ? 'अपने कृषि ऋण, MSP भुगतान और बीमा दावों की स्वयं जांच करें।'
                  : 'Verify your crop loans, MSP payouts & insurance claims transparently.'}
              </h1>
              <p className="mt-3 text-sm text-white/80 leading-relaxed">
                {isHi
                  ? 'निःशुल्क किसान खाता बनाएं — केवल नाम, मोबाइल और पासवर्ड से।'
                  : 'Create your free farmer account in under a minute using just your mobile number.'}
              </p>
            </div>

            <div className="my-6 flex justify-center">
              <img
                src={tractorFieldImg}
                alt="Farmer field illustration"
                className="w-56 h-auto opacity-95"
              />
            </div>

            <div className="p-4 rounded-2xl bg-white/10 border border-white/15 text-xs space-y-2">
              <div className="flex items-center gap-2 font-bold text-tint">
                <ShieldCheck className="w-4 h-4 shrink-0" />
                <span>{isHi ? 'गोपनीयता सुरक्षा' : 'Privacy First'}</span>
              </div>
              <p className="text-white/85 leading-relaxed">
                {isHi
                  ? 'KisanVerify एक स्वतंत्र प्रोटोटाइप है। साइन-अप के लिए आधार या पैन की आवश्यकता नहीं है।'
                  : 'KisanVerify is an independent prototype. No Aadhaar or PAN is required to sign up.'}
              </p>
            </div>
          </div>

          {/* Right Form Panel */}
          <div className="lg:col-span-7 p-6 sm:p-8 md:p-10">
            {/* Step Indicator */}
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl sm:text-2xl font-bold text-charcoal">
                  {step === 'details' && (isHi ? 'किसान खाता बनाएं' : 'Create Farmer Account')}
                  {step === 'otp' && (isHi ? 'मोबाइल सत्यापन' : 'Verify Your Number')}
                  {step === 'success' && (isHi ? 'खाता तैयार है!' : 'Account Verified!')}
                </h2>
                <p className="text-xs text-charcoal-muted mt-1">
                  {step === 'details' &&
                    (isHi
                      ? 'स्वतंत्र प्रोटोटाइप • आधार/पैन की आवश्यकता नहीं'
                      : 'Independent prototype • No Aadhaar or PAN needed now')}
                  {step === 'otp' &&
                    (isHi
                      ? `${targetMasked} पर भेजा गया 6 अंकों का कोड दर्ज करें`
                      : `Enter the 6-digit code sent to ${targetMasked}`)}
                </p>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-tint text-forest text-[11px] font-bold">
                {step === 'details' ? '1 / 2' : step === 'otp' ? '2 / 2' : 'Done'}
              </span>
            </div>

            {/* Error Alert Summary */}
            {errorMsg && (
              <div
                role="alert"
                aria-live="polite"
                className="mb-5 p-3.5 rounded-2xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium space-y-1.5"
              >
                <p>{errorMsg}</p>
                {alreadyRegistered && (
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-1 font-bold text-forest underline"
                  >
                    <span>{isHi ? 'लॉगिन पेज पर जाएं' : 'Go to Login'}</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                )}
              </div>
            )}

            {/* STEP 1: DETAILS */}
            {step === 'details' && (
              <form onSubmit={handleDetailsSubmit} className="space-y-4" noValidate>
                <div>
                  <label htmlFor="signup-name" className="block text-xs font-bold text-charcoal mb-1.5">
                    {isHi ? 'पूरा नाम *' : 'Full Name *'}
                  </label>
                  <input
                    id="signup-name"
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder={isHi ? 'उदा. रमेश कुमार' : 'e.g. Ramesh Kumar'}
                    className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="signup-mobile" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'मोबाइल नंबर *' : 'Mobile Number *'}
                    </label>
                    <div className="relative">
                      <span className="absolute inset-y-0 left-0 pl-3.5 flex items-center text-xs font-bold text-charcoal-muted">
                        +91
                      </span>
                      <input
                        id="signup-mobile"
                        type="tel"
                        inputMode="numeric"
                        maxLength={10}
                        required
                        value={mobile}
                        onChange={(e) => setMobile(e.target.value.replace(/\D/g, '').slice(0, 10))}
                        placeholder="9876543210"
                        className="w-full pl-12 pr-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                      />
                    </div>
                    {mobile.length > 0 && !isMobileValid && (
                      <p className="mt-1 text-[11px] text-amber-700">
                        {isHi ? '10 अंकों का मान्य नंबर दर्ज करें (6-9 से शुरू)' : 'Enter 10 digits starting with 6-9'}
                      </p>
                    )}
                  </div>

                  <div>
                    <label htmlFor="signup-email" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'ईमेल (वैकल्पिक)' : 'Email (Optional)'}
                    </label>
                    <input
                      id="signup-email"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="farmer@example.com"
                      className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="signup-password" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'पासवर्ड *' : 'Password *'}
                    </label>
                    <div className="relative">
                      <input
                        id="signup-password"
                        type={showPassword ? 'text' : 'password'}
                        required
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
                    <PasswordStrengthMeter password={password} />
                  </div>

                  <div>
                    <label htmlFor="signup-confirm" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'पासवर्ड की पुष्टि करें *' : 'Confirm Password *'}
                    </label>
                    <div className="relative">
                      <input
                        id="signup-confirm"
                        type={showConfirm ? 'text' : 'password'}
                        required
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        placeholder="••••••••"
                        className="w-full pl-4 pr-11 py-3 bg-cream rounded-xl border border-warm-border text-sm text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirm(!showConfirm)}
                        aria-label={showConfirm ? 'Hide confirm password' : 'Show confirm password'}
                        className="absolute inset-y-0 right-0 px-3 flex items-center text-charcoal-muted hover:text-charcoal"
                      >
                        {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label htmlFor="signup-state" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'राज्य (वैकल्पिक)' : 'State (Optional)'}
                    </label>
                    <select
                      id="signup-state"
                      value={stateVal}
                      onChange={(e) => setStateVal(e.target.value)}
                      className="w-full px-3 py-2.5 bg-cream rounded-xl border border-warm-border text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                    >
                      {STATES_LIST.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="signup-district" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'जिला (वैकल्पिक)' : 'District (Optional)'}
                    </label>
                    <div className="relative">
                      <MapPin className="w-3.5 h-3.5 text-charcoal-muted absolute left-3 top-3" />
                      <input
                        id="signup-district"
                        type="text"
                        value={districtVal}
                        onChange={(e) => setDistrictVal(e.target.value)}
                        placeholder="Durg"
                        className="w-full pl-8 pr-3 py-2.5 bg-cream rounded-xl border border-warm-border text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                      />
                    </div>
                  </div>
                  <div>
                    <label htmlFor="signup-lang" className="block text-xs font-bold text-charcoal mb-1.5">
                      {isHi ? 'पसंदीदा भाषा' : 'Preferred Language'}
                    </label>
                    <select
                      id="signup-lang"
                      value={prefLang}
                      onChange={(e) => setPrefLang(e.target.value)}
                      className="w-full px-3 py-2.5 bg-cream rounded-xl border border-warm-border text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-olive"
                    >
                      {SUPPORTED_LANGUAGES.map((l) => (
                        <option key={l.code} value={l.code}>
                          {l.nativeName} ({l.englishName})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* Prototype & Privacy Note */}
                <div className="p-3 rounded-xl bg-tint/60 border border-forest/15 flex items-start gap-2.5 text-[11px] text-charcoal-muted">
                  <Info className="w-4 h-4 text-forest shrink-0 mt-0.5" />
                  <span>
                    {isHi
                      ? 'KisanVerify एक स्वतंत्र कृषि पारदर्शिता प्रोटोटाइप है। अभी आधार या पैन कार्ड की आवश्यकता नहीं है।'
                      : 'KisanVerify is an independent prototype — no Aadhaar or PAN card is needed at sign-up.'}
                  </span>
                </div>

                {/* Consent Checkbox */}
                <label className="flex items-start gap-2.5 text-xs text-charcoal cursor-pointer">
                  <input
                    type="checkbox"
                    checked={acceptedTerms}
                    onChange={(e) => setAcceptedTerms(e.target.checked)}
                    className="mt-0.5 w-4 h-4 rounded border-warm-border text-olive focus:ring-olive"
                  />
                  <span>
                    {isHi ? 'मैं ' : 'I agree to the '}
                    <Link to="/terms" target="_blank" className="font-bold text-forest underline">
                      {isHi ? 'नियम एवं शर्तें' : 'Terms & Conditions'}
                    </Link>
                    {isHi ? ' और ' : ' and '}
                    <Link to="/privacy" target="_blank" className="font-bold text-forest underline">
                      {isHi ? 'गोपनीयता नीति' : 'Privacy Policy'}
                    </Link>
                    {isHi ? ' से सहमत हूँ।' : '.'}
                  </span>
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
                      <span>{isHi ? 'आगे बढ़ें और OTP प्राप्त करें' : 'Continue & Send OTP'}</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>
            )}

            {/* STEP 2: OTP VERIFICATION */}
            {step === 'otp' && (
              <form onSubmit={handleVerifyOtp} className="space-y-6 py-2">
                <div className="p-4 rounded-2xl bg-cream border border-warm-border text-center space-y-4">
                  <p className="text-xs text-charcoal-muted">
                    {isHi
                      ? 'अपने मोबाइल पर प्राप्त 6 अंकों का कोड दर्ज करें (विकास मोड में सर्वर लॉग देखें)'
                      : 'Enter the 6-digit verification code sent to your device'}
                  </p>
                  <OtpInput6 value={otpCode} onChange={setOtpCode} disabled={loading} />
                </div>

                <div className="flex items-center justify-between text-xs">
                  <button
                    type="button"
                    onClick={() => {
                      setStep('details');
                      setErrorMsg(null);
                    }}
                    className="inline-flex items-center gap-1 text-charcoal-muted hover:text-charcoal font-semibold"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>{isHi ? 'मोबाइल नंबर बदलें' : 'Edit mobile number'}</span>
                  </button>

                  <button
                    type="button"
                    disabled={resendCooldown > 0}
                    onClick={handleResendOtp}
                    className="font-bold text-forest hover:underline disabled:text-charcoal-muted disabled:no-underline"
                  >
                    {resendCooldown > 0
                      ? isHi
                        ? `${resendCooldown}s में पुनः भेजें`
                        : `Resend in ${resendCooldown}s`
                      : isHi
                      ? 'कोड पुनः भेजें'
                      : 'Resend OTP'}
                  </button>
                </div>

                <button
                  type="submit"
                  disabled={loading || otpCode.length !== 6}
                  className="w-full h-[52px] rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
                >
                  {loading ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <>
                      <span>{isHi ? 'सत्यापित करें और खाता सक्रिय करें' : 'Verify & Activate Account'}</span>
                      <CheckCircle2 className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>
            )}

            {/* STEP 3: SUCCESS */}
            {step === 'success' && (
              <div className="py-6 text-center space-y-6">
                <div className="w-16 h-16 rounded-full bg-tint text-forest flex items-center justify-center mx-auto">
                  <Sprout className="w-8 h-8" />
                </div>
                <div className="space-y-2">
                  <h3 className="text-xl font-bold text-charcoal">
                    {isHi ? 'स्वागत है! आपका किसान खाता सत्यापित हो गया है।' : 'Welcome! Your farmer account is verified.'}
                  </h3>
                  <p className="text-xs text-charcoal-muted max-w-md mx-auto leading-relaxed">
                    {isHi
                      ? 'बेहतर ऋण और योजना जांच के लिए अपनी भूमि, फसल और बैंक खाते का विवरण जोड़ें, या अभी डैशबोर्ड पर जाएं।'
                      : 'Add your land parcels, crops, and bank accounts in your profile for accurate verification, or skip to your dashboard.'}
                  </p>
                </div>
                <div className="flex flex-col sm:flex-row gap-3 justify-center">
                  <button
                    type="button"
                    onClick={() => navigate('/farmer/profile', { replace: true })}
                    className="px-6 py-3.5 rounded-xl bg-olive hover:bg-forest text-white font-bold text-sm shadow-soft transition-colors"
                  >
                    {isHi ? 'अपनी प्रोफ़ाइल पूरी करें' : 'Complete your profile'}
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('/farmer', { replace: true })}
                    className="px-6 py-3.5 rounded-xl bg-cream border border-warm-border hover:bg-tint/40 text-charcoal font-bold text-sm transition-colors"
                  >
                    {isHi ? 'अभी छोड़ें' : 'Skip for now'}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      <Footer />
      <LanguagePickerModal isOpen={langModalOpen} onClose={() => setLangModalOpen(false)} />
    </div>
  );
};
