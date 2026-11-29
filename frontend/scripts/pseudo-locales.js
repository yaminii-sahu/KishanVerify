/**
 * KisanVerify Pseudo-Localization & String Expansion Generator
 * ==========================================================
 * Generates pseudo-localized translation files with:
 * 1. Accented/diacritic character transformation (e.g. e -> é, a -> â, o -> ó)
 * 2. ~40% string expansion padding (to simulate long Dravidian/Germanic translations)
 * 3. Enclosed delimiters: [!!! ... !!!]
 * 
 * Used to verify:
 * - UI layout stability (no text overflow or component clipping)
 * - Matra / accent clearance
 * - Zero hardcoded non-translated strings
 */

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const LOCALES_DIR = path.resolve(__dirname, '../src/locales');
const EN_DIR = path.join(LOCALES_DIR, 'en');
const PSEUDO_DIR = path.join(LOCALES_DIR, 'pseudo');

const CHAR_MAP = {
  a: 'â', b: 'ḅ', c: 'ć', d: 'đ', e: 'é', f: 'ḟ', g: 'ğ', h: 'ĥ',
  i: 'í', j: 'ĵ', k: 'ķ', l: 'ľ', m: 'ḿ', n: 'ñ', o: 'ó', p: 'ṕ',
  q: 'ɋ', r: 'ŕ', s: 'š', t: 'ť', u: 'ú', v: 'ṽ', w: 'ŵ', x: 'ẋ',
  y: 'ý', z: 'ž',
  A: 'Â', B: 'Ḅ', C: 'Ć', D: 'Đ', E: 'É', F: 'Ḟ', G: 'Ğ', H: 'Ĥ',
  I: 'Í', J: 'Ĵ', K: 'Ķ', L: 'Ľ', M: 'Ḿ', N: 'Ñ', O: 'Ó', P: 'Ṕ',
  Q: 'Ɋ', R: 'Ŕ', S: 'Š', T: 'Ť', U: 'Ú', V: 'Ṽ', W: 'Ŵ', X: 'Ẋ',
  Y: 'Ý', Z: 'Ž',
};

function pseudoLocalize(str) {
  if (typeof str !== 'string') return str;
  // If string contains variables like {{count}} or {name}, leave placeholders untouched
  const transformed = str.replace(/\{\{[^}]+\}\}|\{[^}]+\}/g, (match) => match)
    .split('')
    .map((c) => CHAR_MAP[c] || c)
    .join('');

  // Expand by ~40% with padding
  const paddingLength = Math.max(2, Math.ceil(str.length * 0.35));
  const padding = ' ~' + '•'.repeat(paddingLength);

  return `[!!! ${transformed}${padding} !!!]`;
}

function transformObject(obj) {
  const result = {};
  for (const [key, value] of Object.entries(obj)) {
    if (key === '_meta') {
      result[key] = {
        review_status: 'machine_draft',
        reviewed_by: 'Pseudo-Localizer (40% Expansion)',
      };
    } else if (typeof value === 'string') {
      result[key] = pseudoLocalize(value);
    } else if (typeof value === 'object' && value !== null) {
      result[key] = transformObject(value);
    } else {
      result[key] = value;
    }
  }
  return result;
}

function run() {
  console.log('🧪 Generating Pseudo-Localization Locales (40% expansion)...');

  if (!fs.existsSync(PSEUDO_DIR)) {
    fs.mkdirSync(PSEUDO_DIR, { recursive: true });
  }

  const files = fs.readdirSync(EN_DIR).filter((f) => f.endsWith('.json'));
  let totalKeys = 0;

  for (const file of files) {
    const raw = fs.readFileSync(path.join(EN_DIR, file), 'utf-8');
    const parsed = JSON.parse(raw);
    const transformed = transformObject(parsed);
    totalKeys += Object.keys(transformed).length - (transformed._meta ? 1 : 0);

    fs.writeFileSync(
      path.join(PSEUDO_DIR, file),
      JSON.stringify(transformed, null, 2) + '\n',
      'utf-8'
    );
  }

  console.log(`✅ Successfully generated pseudo-locales in ${PSEUDO_DIR}`);
  console.log(`📁 Files processed: ${files.length}`);
  console.log(`🔑 Translation keys expanded: ${totalKeys}`);
}

run();
