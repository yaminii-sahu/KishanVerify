/**
 * KisanVerify Centralized API Client
 * ==================================
 * - Base URL defaults to '/api/v1' (or VITE_API_URL for cross-domain Vercel -> Render)
 * - Attaches in-memory Bearer access token & `credentials: 'include'`
 * - Silently refreshes once on 401; dispatches `kisanverify:auth-expired` if refresh fails
 * - Never redirects to login on 403, 404, or 500
 */

import { getAccessToken, setAccessToken } from './tokenStore';

export const BASE_API_URL = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '');

export interface ApiToastMessage {
  id: string;
  message: string;
  type: 'error' | 'warning' | 'info' | 'success';
}

type ToastListener = (toast: ApiToastMessage) => void;
const toastListeners: Set<ToastListener> = new Set();

export function subscribeToApiToasts(listener: ToastListener): () => void {
  toastListeners.add(listener);
  return () => {
    toastListeners.delete(listener);
  };
}

export function emitApiToast(message: string, type: ApiToastMessage['type'] = 'error') {
  const toast: ApiToastMessage = {
    id: `toast-${Date.now()}-${Math.random().toString(36).substr(2, 5)}`,
    message,
    type,
  };
  toastListeners.forEach((listener) => listener(toast));

  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('kisanverify:toast', { detail: toast }));
  }
}

export class ApiError extends Error {
  status?: number;
  data?: any;

  constructor(message: string, status?: number, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

let inflightRefresh: Promise<string | null> | null = null;

async function trySilentRefresh(): Promise<string | null> {
  if (inflightRefresh) return inflightRefresh;

  inflightRefresh = (async () => {
    try {
      const res = await fetch(`${BASE_API_URL}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
        headers: { Accept: 'application/json' },
      });
      if (!res.ok) {
        setAccessToken(null);
        return null;
      }
      const data = await res.json();
      if (data?.access_token) {
        setAccessToken(data.access_token);
        return data.access_token as string;
      }
      return null;
    } catch {
      return null;
    } finally {
      inflightRefresh = null;
    }
  })();

  return inflightRefresh;
}

async function authorizedFetch(url: string, init: RequestInit): Promise<Response> {
  const buildHeaders = (token: string | null): HeadersInit => {
    const base: Record<string, string> = {};
    if (init.headers) {
      const h = new Headers(init.headers);
      h.forEach((v, k) => {
        base[k] = v;
      });
    }
    if (token && !base['Authorization']) {
      base['Authorization'] = `Bearer ${token}`;
    }
    return base;
  };

  let res = await fetch(url, {
    ...init,
    credentials: 'include',
    headers: buildHeaders(getAccessToken()),
  });

  if (res.status === 401) {
    const newToken = await trySilentRefresh();
    if (newToken) {
      res = await fetch(url, {
        ...init,
        credentials: 'include',
        headers: buildHeaders(newToken),
      });
    } else if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('kisanverify:auth-expired'));
    }
  }

  return res;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.ok) {
    if (res.status === 204) {
      return {} as T;
    }
    const contentType = res.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      return (await res.json()) as T;
    }
    return (await res.text()) as unknown as T;
  }

  let errorMessage = `Request failed (${res.status})`;
  let errorData: any = null;

  try {
    errorData = await res.json();
    if (errorData?.detail) {
      errorMessage = typeof errorData.detail === 'string' ? errorData.detail : JSON.stringify(errorData.detail);
    } else if (errorData?.message) {
      errorMessage = errorData.message;
    }
  } catch {
    try {
      const text = await res.text();
      if (text) errorMessage = text;
    } catch {
      // ignore
    }
  }

  if (res.status === 401) {
    errorMessage = 'Session expired or unauthorized. Please log in again.';
  } else if (res.status === 403) {
    errorMessage = errorData?.detail || 'You do not have permission to access this resource.';
  } else if (res.status === 404) {
    errorMessage = 'Requested record or resource was not found.';
  } else if (res.status >= 500) {
    errorMessage = 'Server encountered an error. Please try again later.';
  }

  emitApiToast(errorMessage, 'error');
  throw new ApiError(errorMessage, res.status, errorData);
}

function getActiveLang(): string {
  if (typeof localStorage !== 'undefined') {
    return localStorage.getItem('kv_lang') || 'en';
  }
  return 'en';
}

function normalizeUrl(endpoint: string): string {
  if (endpoint.startsWith('http://') || endpoint.startsWith('https://')) {
    return endpoint;
  }
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;

  let base = cleanEndpoint;
  if (!cleanEndpoint.startsWith('/api/v1') && !cleanEndpoint.startsWith('/api/')) {
    base = `${BASE_API_URL}${cleanEndpoint}`;
  }

  if (!base.includes('lang=')) {
    const sep = base.includes('?') ? '&' : '?';
    return `${base}${sep}lang=${encodeURIComponent(getActiveLang())}`;
  }
  return base;
}

export const apiClient = {
  async get<T>(endpoint: string, headers?: HeadersInit): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'GET',
        headers: {
          Accept: 'application/json',
          'Accept-Language': getActiveLang(),
          ...headers,
        },
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async post<T>(endpoint: string, body?: any, headers?: HeadersInit): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'Accept-Language': getActiveLang(),
          ...headers,
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async put<T>(endpoint: string, body?: any, headers?: HeadersInit): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'Accept-Language': getActiveLang(),
          ...headers,
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async patch<T>(endpoint: string, body?: any, headers?: HeadersInit): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'Accept-Language': getActiveLang(),
          ...headers,
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async delete<T>(endpoint: string, headers?: HeadersInit): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'DELETE',
        headers: {
          Accept: 'application/json',
          ...headers,
        },
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async upload<T>(endpoint: string, formData: FormData): Promise<T> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'POST',
        body: formData,
      });
      return await handleResponse<T>(res);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async download(endpoint: string, suggestedFilename?: string): Promise<Blob> {
    const url = normalizeUrl(endpoint);
    try {
      const res = await authorizedFetch(url, {
        method: 'GET',
        headers: {
          Accept: '*/*',
        },
      });

      if (!res.ok) {
        return await handleResponse<Blob>(res);
      }

      const blob = await res.blob();

      if (typeof window !== 'undefined' && suggestedFilename) {
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = suggestedFilename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(downloadUrl);
      }

      return blob;
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      const friendlyMsg = "Can't reach the server, retrying...";
      emitApiToast(friendlyMsg, 'warning');
      throw new ApiError(friendlyMsg, 0, err);
    }
  },

  async checkHealth(): Promise<{ status: string; environment?: string; db?: string }> {
    try {
      const res = await fetch('/health');
      if (res.ok) {
        return await res.json();
      }
      throw new Error(`Health check returned ${res.status}`);
    } catch (err) {
      throw new ApiError("Can't reach the server, retrying...", 0, err);
    }
  },
};
