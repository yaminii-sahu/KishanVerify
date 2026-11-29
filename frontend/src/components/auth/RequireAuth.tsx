import React from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Loader2, ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import { Role } from '../../types';
import { Logo } from '../Logo';

interface RequireAuthProps {
  allowedRoles?: Role[];
  children: React.ReactNode;
}

export const RequireAuth: React.FC<RequireAuthProps> = ({ allowedRoles, children }) => {
  const { isAuthReady, isAuthenticated, role, sessionExpired } = useAuth();
  const { language } = useLanguage();
  const isHi = language === 'hi';
  const location = useLocation();
  const navigate = useNavigate();

  // Wait for initial silent refresh/me restoration before redirecting
  if (!isAuthReady) {
    return (
      <div className="min-h-[100dvh] bg-cream flex flex-col items-center justify-center p-6 text-charcoal">
        <Logo variant="dark" size="sm" showTagline={false} />
        <div className="mt-6 flex items-center gap-2.5 text-xs font-semibold text-charcoal-muted">
          <Loader2 className="w-4 h-4 animate-spin text-forest" />
          <span>{isHi ? 'सत्र की जांच हो रही है...' : 'Restoring your session...'}</span>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    const nextPath = `${location.pathname}${location.search || ''}`;
    return (
      <Navigate
        to={`/login?next=${encodeURIComponent(nextPath)}`}
        state={{ from: location, sessionExpired }}
        replace
      />
    );
  }

  if (allowedRoles && !allowedRoles.includes(role)) {
    const homeForRole = role === 'bank_officer' || role === 'admin' ? '/admin' : '/farmer';
    return (
      <div className="min-h-[100dvh] bg-cream flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-md bg-cream-surface rounded-3xl p-8 border border-warm-border shadow-card text-center space-y-4">
          <div className="w-14 h-14 rounded-2xl bg-red-50 text-red-700 flex items-center justify-center mx-auto">
            <ShieldAlert className="w-7 h-7" />
          </div>
          <p className="text-xs font-bold uppercase tracking-wider text-red-700">403 Forbidden</p>
          <h1 className="text-xl font-bold text-charcoal">
            {isHi ? 'इस पृष्ठ की अनुमति नहीं है' : 'Access Denied'}
          </h1>
          <p className="text-xs text-charcoal-muted leading-relaxed">
            {isHi
              ? 'आपके वर्तमान खाते की भूमिका को इस अनुभाग को देखने की अनुमति नहीं है।'
              : 'Your current account role does not have permission to access this portal.'}
          </p>
          <button
            type="button"
            onClick={() => navigate(homeForRole, { replace: true })}
            className="px-6 py-3 rounded-xl bg-olive hover:bg-forest text-white text-xs font-bold shadow-soft transition-colors"
          >
            {isHi ? 'अपने डैशबोर्ड पर जाएं' : 'Go to My Dashboard'}
          </button>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
