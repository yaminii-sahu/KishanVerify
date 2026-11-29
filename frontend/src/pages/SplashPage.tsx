import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Logo } from '../components/Logo';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { SUPPORTED_LANGUAGES } from '../lib/languages';
import { LanguagePickerModal } from '../components/LanguagePickerModal';
import { authApi, setAccessToken } from '../services/authApi';
import { User, ShieldCheck, ArrowRight, Globe, Sparkles, Loader2 } from 'lucide-react';

export const SplashPage: React.FC = () => {
  const navigate = useNavigate();
  const { login, setDemoMode } = useAuth();
  const { language, setLanguage } = useLanguage();
  const isHi = language === 'hi';
  const [langModalOpen, setLangModalOpen] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const activeLang = SUPPORTED_LANGUAGES.find((l) => l.code === language) || SUPPORTED_LANGUAGES[0];

  const handleDemoFarmer = async () => {
    setDemoLoading(true);
    try {
      const session = await authApi.demoLogin('farmer');
      setAccessToken(session.access_token);
      setDemoMode(true);
      if (session.user.preferred_language) {
        setLanguage(session.user.preferred_language as any);
      }
      login('farmer', {
        id: String(session.user.id),
        name: session.user.full_name,
        full_name: session.user.full_name,
        phone: session.user.mobile || '',
        role: 'farmer',
        farmerId: session.user.farmer_ref || 'FV12345',
        farmer_ref: session.user.farmer_ref,
        is_demo: true,
      });
      navigate('/farmer');
    } catch {
      navigate('/login');
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-cream flex flex-col justify-between items-center px-4 py-6 max-w-md mx-auto text-center relative">
      {/* Top Header Bar with Language Picker */}
      <div className="w-full flex justify-end pt-2 pb-1">
        <button
          onClick={() => setLangModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-cream-surface border border-warm-border text-charcoal hover:bg-tint/60 text-xs font-semibold shadow-soft transition-colors"
          aria-label="Select Language"
        >
          <Globe className="w-3.5 h-3.5 text-forest" />
          <span>{activeLang.nativeName}</span>
        </button>
      </div>

      {/* Top Centered Logo & Tagline */}
      <div className="flex-1 flex flex-col items-center justify-center py-6">
        <Logo variant="tile" size="xl" showTagline={true} stacked={true} />
      </div>

      {/* Action Buttons */}
      <div className="w-full space-y-3 pb-4">
        <button
          onClick={() => navigate('/login')}
          className="w-full h-[52px] py-3.5 px-6 rounded-xl bg-forest hover:bg-forest-dark text-white font-bold text-base shadow-soft flex items-center justify-center gap-2.5 transition-all active:scale-[0.98]"
        >
          <User className="w-5 h-5 text-tint" />
          <span>{isHi ? 'लॉगिन करें (किसान / बैंक)' : 'Sign In (Farmer / Bank)'}</span>
        </button>

        <button
          onClick={() => navigate('/signup')}
          className="w-full h-[52px] py-3.5 px-6 rounded-xl bg-cream-surface hover:bg-tint text-charcoal font-bold text-base border border-warm-border shadow-soft flex items-center justify-center gap-2.5 transition-all active:scale-[0.98]"
        >
          <ShieldCheck className="w-5 h-5 text-forest" />
          <span>{isHi ? 'नया किसान खाता बनाएं' : 'Create Farmer Account'}</span>
        </button>

        <button
          onClick={handleDemoFarmer}
          disabled={demoLoading}
          className="w-full h-[46px] py-2.5 px-5 rounded-xl bg-tint/80 hover:bg-tint text-forest font-bold text-sm border border-forest/15 flex items-center justify-center gap-2 transition-all disabled:opacity-60"
        >
          {demoLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          <span>{isHi ? 'डेमो मोड आज़माएं (केवल डेमो डेटा)' : 'Try Demo Mode (Demo data only)'}</span>
        </button>

        {/* 4-Step Interactive Tour Link */}
        <div className="pt-2 flex items-center justify-center gap-3 text-xs text-charcoal-muted">
          <button
            onClick={() => navigate('/onboarding')}
            className="hover:text-forest font-semibold inline-flex items-center gap-1"
          >
            <span>{isHi ? 'यह कैसे काम करता है (4-चरण टूर)' : 'How it works (4-step tour)'}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <LanguagePickerModal
        isOpen={langModalOpen}
        onClose={() => setLangModalOpen(false)}
      />
    </div>
  );
};
