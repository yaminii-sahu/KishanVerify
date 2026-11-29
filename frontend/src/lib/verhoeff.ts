/**
 * Verhoeff Algorithm for 12-digit Aadhaar Checksum Validation
 */

const D_TABLE = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
  [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
  [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
  [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
  [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
  [5, 6, 7, 8, 9, 0, 1, 2, 3, 4],
  [6, 7, 8, 9, 5, 1, 2, 3, 4, 0],
  [7, 8, 9, 5, 6, 2, 3, 4, 0, 1],
  [8, 9, 5, 6, 7, 3, 4, 0, 1, 2],
  [9, 5, 6, 7, 8, 4, 0, 1, 2, 3],
];

const P_TABLE = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
  [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
  [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
  [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
  [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
  [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
  [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
  [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
];

export function validateVerhoeff(numStr: string): boolean {
  const cleaned = numStr.replace(/[\s-]/g, '');
  if (!/^\d+$/.test(cleaned)) return false;
  let c = 0;
  const digits = cleaned.split('').reverse().map(Number);
  for (let i = 0; i < digits.length; i++) {
    c = D_TABLE[c][P_TABLE[i % 8][digits[i]]];
  }
  return c === 0;
}
