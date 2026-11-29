import React from 'react';
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import fs from 'fs';
import path from 'path';
import i18n from '../lib/i18n';
import { LanguageProvider, useLanguage } from '../context/LanguageContext';
import { SUPPORTED_LANGUAGES, getLanguageInfo, isLanguageReviewed, isTtsSupportedForLang } from '../lib/languages';
import { formatCurrency, formatNumber, formatDate } from '../lib/formatters';
import { DraftLanguageBanner } from '../components/DraftLanguageBanner';
import { LanguagePickerModal } from '../components/LanguagePickerModal';

describe('Multilingual i18n System Tests', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en');
  });

  describe('1. Locale Catalog Key Parity & Integrity', () => {
    const localesDir = path.resolve(__dirname, '../locales');
    const enDir = path.join(localesDir, 'en');
    const namespaces = fs
      .readdirSync(enDir)
      .filter((f) => f.endsWith('.json'))
      .map((f) => f.replace('.json', ''));

    it('has all 16 standard namespaces in the baseline English locale', () => {
      expect(namespaces.length).toBeGreaterThanOrEqual(16);
      expect(namespaces).toContain('common');
      expect(namespaces).toContain('nav');
      expect(namespaces).toContain('home');
      expect(namespaces).toContain('loans');
      expect(namespaces).toContain('msp');
      expect(namespaces).toContain('insurance');
      expect(namespaces).toContain('schemes');
      expect(namespaces).toContain('documents');
      expect(namespaces).toContain('mandi');
      expect(namespaces).toContain('weather');
      expect(namespaces).toContain('offices');
      expect(namespaces).toContain('contact');
      expect(namespaces).toContain('grievance');
      expect(namespaces).toContain('reports');
      expect(namespaces).toContain('errors');
      expect(namespaces).toContain('policy');
    });

    SUPPORTED_LANGUAGES.forEach((langConfig) => {
      it(`language "${langConfig.code}" (${langConfig.englishName}) has all required namespaces and non-empty keys`, () => {
        const langDir = path.join(localesDir, langConfig.code);
        expect(fs.existsSync(langDir)).toBe(true);

        namespaces.forEach((ns) => {
          const filePath = path.join(langDir, `${ns}.json`);
          expect(fs.existsSync(filePath), `Missing ${ns}.json in ${langConfig.code}`).toBe(true);

          const content = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
          expect(content).toBeDefined();

          // Check metadata
          if (content._meta) {
            if (langConfig.code === 'en' || langConfig.code === 'hi') {
              expect(content._meta.review_status).toBe('reviewed');
            } else {
              expect(content._meta.review_status).toBe('machine_draft');
            }
          }

          // Compare keys with English baseline
          const enContent = JSON.parse(fs.readFileSync(path.join(enDir, `${ns}.json`), 'utf-8'));
          const enKeys = Object.keys(enContent).filter((k) => k !== '_meta');
          const langKeys = Object.keys(content).filter((k) => k !== '_meta');

          enKeys.forEach((k) => {
            expect(langKeys).toContain(k);
            expect(content[k]).toBeTruthy();
          });
        });
      });
    });
  });

  describe('2. Language Configuration and Review Status', () => {
    it('defines 11 official Indian languages plus English with native script and names', () => {
      expect(SUPPORTED_LANGUAGES.length).toBe(11);
      const codes = SUPPORTED_LANGUAGES.map((l) => l.code);
      expect(codes).toEqual(['en', 'hi', 'mr', 'gu', 'pa', 'bn', 'or', 'ta', 'te', 'kn', 'ml']);
    });

    it('identifies English and Hindi as reviewed, and regional languages as draft', () => {
      expect(isLanguageReviewed('en')).toBe(true);
      expect(isLanguageReviewed('hi')).toBe(true);
      expect(isLanguageReviewed('mr')).toBe(false);
      expect(isLanguageReviewed('gu')).toBe(false);
      expect(isLanguageReviewed('ta')).toBe(false);
      expect(isLanguageReviewed('bn')).toBe(false);
    });

    it('returns valid config object for any supported language', () => {
      const mr = getLanguageInfo('mr');
      expect(mr.englishName).toBe('Marathi');
      expect(mr.nativeName).toBe('मराठी');
      expect(mr.script).toBe('Devanagari');
      expect(mr.reviewStatus).toBe('machine_draft');

      const hi = getLanguageInfo('hi');
      expect(hi.reviewStatus).toBe('reviewed');
    });

    it('correctly reports Odia (or) as having no TTS voice yet', () => {
      expect(isTtsSupportedForLang('hi')).toBe(true);
      expect(isTtsSupportedForLang('en')).toBe(true);
      expect(isTtsSupportedForLang('or')).toBe(false);
    });
  });

  describe('3. Formatter Functions per Locale', () => {
    it('formats currency correctly in English and Hindi', () => {
      const enCur = formatCurrency(45000, 'en');
      expect(enCur).toContain('45,000');
      expect(enCur).toContain('₹');

      const hiCur = formatCurrency(45000, 'hi');
      expect(hiCur).toContain('45,000');
      expect(hiCur).toContain('₹');
    });

    it('formats dates consistently', () => {
      const formatted = formatDate('2024-03-15', 'en');
      expect(formatted).toBeTruthy();
      expect(typeof formatted).toBe('string');
    });

    it('formats numbers with grouping', () => {
      expect(formatNumber(1234567, 'en')).toContain('12,34,567');
      expect(formatNumber(500, 'en')).toBe('500');
    });
  });

  describe('4. DraftLanguageBanner Component', () => {
    function BannerConsumer() {
      const { setLanguage } = useLanguage();
      return (
        <div>
          <button data-testid="set-hi" onClick={() => setLanguage('hi')}>
            Hindi
          </button>
          <button data-testid="set-mr" onClick={() => setLanguage('mr')}>
            Marathi
          </button>
          <button data-testid="set-en" onClick={() => setLanguage('en')}>
            English
          </button>
          <DraftLanguageBanner />
        </div>
      );
    }

    it('does not render banner when language is English or Hindi', () => {
      render(
        <LanguageProvider>
          <BannerConsumer />
        </LanguageProvider>
      );
      expect(screen.queryByTestId('draft-language-banner')).toBeNull();

      fireEvent.click(screen.getByTestId('set-hi'));
      expect(screen.queryByTestId('draft-language-banner')).toBeNull();
    });

    it('renders banner when switching to a regional draft language like Marathi', () => {
      render(
        <LanguageProvider>
          <BannerConsumer />
        </LanguageProvider>
      );

      fireEvent.click(screen.getByTestId('set-mr'));
      expect(screen.getByTestId('draft-language-banner')).toBeInTheDocument();
      expect(screen.getByText(/मराठी Draft/i)).toBeInTheDocument();
    });
  });

  describe('5. LanguagePickerModal Component', () => {
    it('renders all 11 languages with their native and English names', () => {
      const onClose = () => {};
      render(
        <LanguageProvider>
          <LanguagePickerModal isOpen={true} onClose={onClose} />
        </LanguageProvider>
      );

      expect(screen.getByText(/Choose Language/i)).toBeInTheDocument();
      expect(screen.getByText('मराठी')).toBeInTheDocument();
      expect(screen.getByText('ગુજરાતી')).toBeInTheDocument();
      expect(screen.getByText('ਪੰਜਾਬੀ')).toBeInTheDocument();
      expect(screen.getByText('বাংলা')).toBeInTheDocument();
      expect(screen.getByText('ଓଡ଼ିଆ')).toBeInTheDocument();
      expect(screen.getByText('தமிழ்')).toBeInTheDocument();
      expect(screen.getByText('తెలుగు')).toBeInTheDocument();
      expect(screen.getByText('ಕನ್ನಡ')).toBeInTheDocument();
      expect(screen.getByText('മലയാളം')).toBeInTheDocument();
      expect(screen.getAllByText('Reviewed').length).toBe(2);
      expect(screen.getAllByText('Draft').length).toBe(9);
    });

    it('allows changing language by clicking a language tile', async () => {
      let closed = false;
      render(
        <LanguageProvider>
          <LanguagePickerModal isOpen={true} onClose={() => { closed = true; }} />
        </LanguageProvider>
      );

      const marathiButton = screen.getByRole('button', { name: /मराठी/i });
      await act(async () => {
        fireEvent.click(marathiButton);
      });
      expect(closed).toBe(true);
      expect(i18n.language).toBe('mr');
    });
  });

  describe('6. Screen-level No Raw Keys Assertion', () => {
    function DummyScreen() {
      const { t } = useLanguage();
      return (
        <div>
          <h1>{t('nav.home', 'Home')}</h1>
          <p>{t('msp.card_title', 'MSP Payment Status')}</p>
          <span>{t('insurance.card_title', 'Crop Insurance Claim Verification')}</span>
        </div>
      );
    }

    it('renders translated strings without raw namespace prefixes for en, hi, and mr', async () => {
      const { rerender } = render(
        <LanguageProvider>
          <DummyScreen />
        </LanguageProvider>
      );

      // In English
      expect(screen.getByRole('heading', { level: 1 })).not.toHaveTextContent('nav.home');
      expect(screen.getByRole('heading', { level: 1 }).textContent).toBeTruthy();

      // Switch to Hindi
      await act(async () => {
        await i18n.changeLanguage('hi');
      });
      rerender(
        <LanguageProvider>
          <DummyScreen />
        </LanguageProvider>
      );
      expect(screen.getByRole('heading', { level: 1 })).not.toHaveTextContent('nav.home');

      // Switch to Marathi
      await act(async () => {
        await i18n.changeLanguage('mr');
      });
      rerender(
        <LanguageProvider>
          <DummyScreen />
        </LanguageProvider>
      );
      expect(screen.getByRole('heading', { level: 1 })).not.toHaveTextContent('nav.home');
    });
  });
});
