import React, { createContext, useContext, useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import i18n, { NAMESPACES } from '../lib/i18n';
import { Language } from '../types';
import { formatCurrency as fmtCurrency, formatNumber as fmtNumber, formatDate as fmtDate } from '../lib/formatters';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  toggleLanguage: () => void;
  t: (key: string, options?: any) => string;
  useNativeNumerals: boolean;
  setUseNativeNumerals: (enabled: boolean) => void;
  formatCurrency: (amount: number | null | undefined) => string;
  formatNumber: (val: number | null | undefined, decimals?: number) => string;
  formatDate: (dateInput: string | Date | null | undefined) => string;
}

const LanguageContext = createContext<LanguageContextType>({
  language: 'en',
  setLanguage: () => {},
  toggleLanguage: () => {},
  t: (key: string) => key,
  useNativeNumerals: false,
  setUseNativeNumerals: () => {},
  formatCurrency: (amount) => `₹${amount || 0}`,
  formatNumber: (val) => String(val || 0),
  formatDate: (dateInput) => String(dateInput || ''),
});

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { t: i18nTranslate } = useTranslation([...NAMESPACES]);

  const [language, setLanguageState] = useState<Language>(() => {
    return (localStorage.getItem('kv_lang') as Language) || i18n.language || 'en';
  });

  const [useNativeNumerals, setUseNativeNumeralsState] = useState<boolean>(() => {
    return localStorage.getItem('kv_native_numerals') === 'true';
  });

  // Sync with document element & i18n
  useEffect(() => {
    if (i18n.language !== language) {
      i18n.changeLanguage(language);
    }
    if (typeof document !== 'undefined') {
      document.documentElement.lang = language;
    }
  }, [language]);

  const setLanguage = (lang: Language) => {
    setLanguageState(lang);
    localStorage.setItem('kv_lang', lang);
    i18n.changeLanguage(lang);
    if (typeof document !== 'undefined') {
      document.documentElement.lang = lang;
    }
  };

  const setUseNativeNumerals = (enabled: boolean) => {
    setUseNativeNumeralsState(enabled);
    localStorage.setItem('kv_native_numerals', String(enabled));
  };

  const toggleLanguage = () => {
    const nextLang = language === 'en' ? 'hi' : 'en';
    setLanguage(nextLang);
  };

  const t = (key: string, options?: any): string => {
    if (!key) return '';

    // 1. Explicit namespace syntax (e.g. "nav:home")
    if (key.includes(':')) {
      return String(i18nTranslate(key, { ...options, defaultValue: key }) || key);
    }

    // 2. Dot-separated namespace syntax (e.g. "nav.home" -> "nav:home", "home.summary_sub" -> "home:summary_sub")
    const dotIdx = key.indexOf('.');
    if (dotIdx > 0) {
      const ns = key.slice(0, dotIdx);
      const rest = key.slice(dotIdx + 1);
      const nsKey = `${ns}:${rest}`;
      if (i18n.exists(nsKey, options)) {
        return String(i18nTranslate(nsKey, options));
      }
      const resDirect = i18nTranslate(nsKey, { ...options, defaultValue: '' });
      if (resDirect && resDirect !== nsKey && resDirect !== rest) {
        return String(resDirect);
      }
    }

    // 3. Default common namespace
    const commonKey = `common:${key}`;
    if (i18n.exists(commonKey, options)) {
      return String(i18nTranslate(commonKey, options));
    }

    return String(i18nTranslate(key, { ...options, defaultValue: options?.defaultValue ?? key }) || options?.defaultValue || key);
  };

  const formatCurrency = (amount: number | null | undefined): string => {
    return fmtCurrency(amount, language, useNativeNumerals);
  };

  const formatNumber = (val: number | null | undefined, decimals: number = 0): string => {
    return fmtNumber(val, language, decimals, useNativeNumerals);
  };

  const formatDate = (dateInput: string | Date | null | undefined): string => {
    return fmtDate(dateInput, language);
  };

  return (
    <LanguageContext.Provider
      value={{
        language,
        setLanguage,
        toggleLanguage,
        t,
        useNativeNumerals,
        setUseNativeNumerals,
        formatCurrency,
        formatNumber,
        formatDate,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
