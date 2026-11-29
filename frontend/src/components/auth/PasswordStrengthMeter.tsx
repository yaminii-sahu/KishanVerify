import React from 'react';

interface PasswordStrengthMeterProps {
  password: string;
  labels?: {
    weak?: string;
    fair?: string;
    good?: string;
    strong?: string;
    hint?: string;
  };
}

export function evaluatePasswordStrength(pw: string): {
  score: 0 | 1 | 2 | 3 | 4;
  labelKey: 'weak' | 'fair' | 'good' | 'strong';
  colorClass: string;
} {
  if (!pw || pw.length < 8) {
    return { score: pw.length > 0 ? 1 : 0, labelKey: 'weak', colorClass: 'bg-red-500' };
  }
  let points = 1;
  if (pw.length >= 10) points += 1;
  if (/[0-9]/.test(pw) || /[^a-zA-Z0-9]/.test(pw)) points += 1;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) points += 1;

  if (points <= 1) return { score: 1, labelKey: 'weak', colorClass: 'bg-red-500' };
  if (points === 2) return { score: 2, labelKey: 'fair', colorClass: 'bg-amber-500' };
  if (points === 3) return { score: 3, labelKey: 'good', colorClass: 'bg-olive' };
  return { score: 4, labelKey: 'strong', colorClass: 'bg-forest' };
}

export const PasswordStrengthMeter: React.FC<PasswordStrengthMeterProps> = ({ password, labels }) => {
  const { score, labelKey, colorClass } = evaluatePasswordStrength(password);
  if (!password) return null;

  const textMap = {
    weak: labels?.weak || 'Weak (min 8 chars)',
    fair: labels?.fair || 'Fair',
    good: labels?.good || 'Good',
    strong: labels?.strong || 'Strong',
  };

  return (
    <div className="mt-2 space-y-1" aria-live="polite">
      <div className="grid grid-cols-4 gap-1.5">
        {[1, 2, 3, 4].map((bar) => (
          <div
            key={bar}
            className={`h-1.5 rounded-full transition-colors ${
              bar <= score ? colorClass : 'bg-warm-border'
            }`}
          />
        ))}
      </div>
      <div className="flex items-center justify-between text-[11px] text-charcoal-muted">
        <span>{textMap[labelKey]}</span>
        <span>{labels?.hint || 'Use 8+ characters'}</span>
      </div>
    </div>
  );
};
