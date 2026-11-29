/**
 * Authentication & Session API Client
 * =====================================
 * - Keeps short-lived Bearer access token strictly in memory (never localStorage)
 * - Uses `credentials: 'include'` so httpOnly refresh cookie works cross-origin
 */

import { BASE_API_URL } from '../lib/api';

let inMemoryAccessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export interface AuthUserDTO {
  id: number;
  full_name: string;
  mobile: string | null;
  email: string | null;
  role: 'farmer' | 'bank_officer' | 'admin';
  bank_id: string | null;
  preferred_language: string;
  farmer_ref: string | null;
  is_demo: boolean;
  mobile_verified: boolean;
  email_verified: boolean;
  last_login_at?: string | null;
  created_at?: string | null;
}

export interface AuthSessionResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUserDTO;
}

export interface SignupPayload {
  full_name: string;
  mobile: string;
  email?: string;
  password: string;
  preferred_language: string;
  state?: string;
  district?: string;
  accepted_terms: boolean;
}

export interface SignupResponse {
  status: 'otp_required';
  message: string;
  channel: 'mobile' | 'email';
  provider: string;
  target_masked: string;
  farmer_ref: string;
}

export interface SessionInfoDTO {
  session_id: string;
  user_agent: string;
  ip_address: string;
  remember_me: boolean;
  is_current: boolean;
  created_at: string | null;
  expires_at: string | null;
}

export interface InviteDTO {
  invite_id: string;
  email: string;
  role: 'bank_officer' | 'admin';
  bank_id: string | null;
  status: 'pending' | 'accepted' | 'expired' | 'revoked';
  expires_at: string;
  created_at: string | null;
}

export class AuthApiError extends Error {
  status: number;
  detail: any;

  constructor(message: string, status: number, detail?: any) {
    super(message);
    this.name = 'AuthApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function authFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${BASE_API_URL}/auth${path}`;
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(options.headers as Record<string, string>),
  };
  if (inMemoryAccessToken && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${inMemoryAccessToken}`;
  }

  let res: Response;
  try {
    res = await fetch(url, {
      ...options,
      headers,
      credentials: 'include',
    });
  } catch (err) {
    throw new AuthApiError('Server is waking up or unreachable. Please wait and retry.', 0, err);
  }

  let data: any = null;
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    try {
      data = await res.json();
    } catch {
      data = null;
    }
  }

  if (!res.ok) {
    const detail = data?.detail ?? data;
    const msg =
      typeof detail === 'string'
        ? detail
        : detail?.message || `Request failed (${res.status})`;
    throw new AuthApiError(msg, res.status, detail);
  }

  return data as T;
}

export const authApi = {
  signup: (payload: SignupPayload) =>
    authFetch<SignupResponse>('/signup', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  verifyMobileOtp: (target: string, code: string) =>
    authFetch<AuthSessionResponse>('/verify-mobile', {
      method: 'POST',
      body: JSON.stringify({ target, code }),
    }),

  verifyEmailOtp: (target: string, code: string) =>
    authFetch<AuthSessionResponse>('/verify-email', {
      method: 'POST',
      body: JSON.stringify({ target, code }),
    }),

  resendOtp: (target: string, channel: 'mobile' | 'email' = 'mobile', purpose = 'verify_mobile') =>
    authFetch<{ status: string; message: string; target_masked?: string }>('/resend-otp', {
      method: 'POST',
      body: JSON.stringify({ target, channel, purpose }),
    }),

  login: (identifier: string, password: string, remember_me = false) =>
    authFetch<AuthSessionResponse>('/login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password, remember_me }),
    }),

  demoLogin: (role: 'farmer' | 'bank_officer' | 'admin' = 'farmer') =>
    authFetch<AuthSessionResponse>('/demo-login', {
      method: 'POST',
      body: JSON.stringify({ role }),
    }),

  refresh: () =>
    authFetch<AuthSessionResponse>('/refresh', {
      method: 'POST',
    }),

  logout: () =>
    authFetch<{ status: string }>('/logout', {
      method: 'POST',
    }),

  me: () => authFetch<{ user: AuthUserDTO }>('/me', { method: 'GET' }),

  forgotPassword: (identifier: string) =>
    authFetch<{ status: string; message: string }>('/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ identifier }),
    }),

  resetPassword: (payload: {
    identifier?: string;
    otp_code?: string;
    reset_token?: string;
    new_password: string;
  }) =>
    authFetch<{ status: string; message: string }>('/reset-password', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  changePassword: (current_password: string, new_password: string) =>
    authFetch<{ status: string; message: string }>('/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
    }),

  listSessions: () =>
    authFetch<{ sessions: SessionInfoDTO[] }>('/sessions', { method: 'GET' }),

  revokeOtherSessions: () =>
    authFetch<{ status: string; revoked_count: number }>('/sessions', {
      method: 'DELETE',
    }),

  createInvite: (email: string, role: 'bank_officer' | 'admin', bank_id?: string) =>
    authFetch<{
      invite_id: string;
      email: string;
      role: string;
      bank_id: string | null;
      expires_at: string;
      invite_token: string;
    }>('/invites', {
      method: 'POST',
      body: JSON.stringify({ email, role, bank_id }),
    }),

  listInvites: () => authFetch<{ invites: InviteDTO[] }>('/invites', { method: 'GET' }),

  revokeInvite: (inviteId: string) =>
    authFetch<{ status: string; invite_id: string }>(`/invites/${encodeURIComponent(inviteId)}`, {
      method: 'DELETE',
    }),

  acceptInvite: (payload: {
    token: string;
    full_name: string;
    mobile?: string;
    password: string;
    preferred_language?: string;
  }) =>
    authFetch<AuthSessionResponse>('/accept-invite', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteAccount: (password: string) =>
    authFetch<{ status: string; message: string }>('/me', {
      method: 'DELETE',
      body: JSON.stringify({ password }),
    }),
};
