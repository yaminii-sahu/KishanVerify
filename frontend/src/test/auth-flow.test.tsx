import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { LanguageProvider } from '../context/LanguageContext';
import { AuthProvider } from '../context/AuthContext';
import { SignupPage } from '../pages/SignupPage';
import { LoginPage, getSafeNextUrl } from '../pages/LoginPage';
import { RequireAuth } from '../components/auth/RequireAuth';
import { authApi } from '../services/authApi';

describe('Authentication UI & Route Guards', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('prevents open redirects via getSafeNextUrl allowlist', () => {
    expect(getSafeNextUrl('/farmer/loans', '/farmer')).toBe('/farmer/loans');
    expect(getSafeNextUrl('//evil.com/phish', '/farmer')).toBe('/farmer');
    expect(getSafeNextUrl('https://evil.com', '/farmer')).toBe('/farmer');
    expect(getSafeNextUrl('/\\evil.com', '/farmer')).toBe('/farmer');
    expect(getSafeNextUrl(null, '/farmer')).toBe('/farmer');
  });

  it('SignupPage validates terms & mobile and advances to OTP step on valid submission', async () => {
    vi.spyOn(authApi, 'refresh').mockRejectedValueOnce(new Error('no session'));
    const signupSpy = vi.spyOn(authApi, 'signup').mockResolvedValueOnce({
      status: 'otp_required',
      message: 'Account created.',
      channel: 'mobile',
      provider: 'console',
      target_masked: '+919****3210',
      farmer_ref: 'FV99999',
    });

    render(
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/signup']}>
            <Routes>
              <Route path="/signup" element={<SignupPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    );

    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Sita Devi' } });
    fireEvent.change(screen.getByLabelText(/Mobile Number/i), { target: { value: '9876543210' } });
    fireEvent.change(screen.getByLabelText(/^Password/i), { target: { value: 'StrongPass123' } });
    fireEvent.change(screen.getByLabelText(/^Confirm Password/i), { target: { value: 'StrongPass123' } });

    // Submit without accepting terms -> validation error
    fireEvent.click(screen.getByRole('button', { name: /Continue & Send OTP/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Terms & Conditions/i);
    expect(signupSpy).not.toHaveBeenCalled();

    // Accept terms and submit -> transitions to OTP verification step
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Continue & Send OTP/i }));

    await waitFor(() => {
      expect(signupSpy).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText(/Verify Your Number/i)).toBeInTheDocument();
  });

  it('LoginPage handles Demo Mode login and redirects farmer to /farmer', async () => {
    vi.spyOn(authApi, 'refresh').mockRejectedValueOnce(new Error('no session'));
    const demoSpy = vi.spyOn(authApi, 'demoLogin').mockResolvedValueOnce({
      access_token: 'mock-access-token',
      token_type: 'bearer',
      expires_in: 900,
      user: {
        id: 1,
        full_name: 'Ramesh Kumar',
        mobile: '+919876543210',
        email: 'ramesh.kumar@example.com',
        role: 'farmer',
        bank_id: null,
        preferred_language: 'en',
        farmer_ref: 'FV12345',
        is_demo: true,
        mobile_verified: true,
        email_verified: true,
      },
    });

    render(
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/login']}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/farmer" element={<div>Farmer Dashboard Mock</div>} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    );

    const demoBtn = await screen.findByRole('button', { name: /Demo Farmer/i });
    fireEvent.click(demoBtn);

    await waitFor(() => {
      expect(demoSpy).toHaveBeenCalledWith('farmer');
    });
    expect(await screen.findByText(/Farmer Dashboard Mock/i)).toBeInTheDocument();
  });

  it('RequireAuth redirects unauthenticated users to /login with next param', async () => {
    vi.spyOn(authApi, 'refresh').mockRejectedValueOnce(new Error('unauthenticated'));

    render(
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/farmer/profile']}>
            <Routes>
              <Route
                path="/farmer/profile"
                element={
                  <RequireAuth allowedRoles={['farmer']}>
                    <div>Protected Profile</div>
                  </RequireAuth>
                }
              />
              <Route path="/login" element={<div>Login Screen</div>} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    );

    expect(await screen.findByText(/Login Screen/i)).toBeInTheDocument();
  });

  it('RequireAuth shows 403 Forbidden when a farmer tries to access /admin', async () => {
    vi.spyOn(authApi, 'refresh').mockResolvedValueOnce({
      access_token: 'farmer-token',
      token_type: 'bearer',
      expires_in: 900,
      user: {
        id: 1,
        full_name: 'Ramesh Kumar',
        mobile: '+919876543210',
        email: null,
        role: 'farmer',
        bank_id: null,
        preferred_language: 'en',
        farmer_ref: 'FV12345',
        is_demo: false,
        mobile_verified: true,
        email_verified: false,
      },
    });

    render(
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/admin']}>
            <Routes>
              <Route
                path="/admin"
                element={
                  <RequireAuth allowedRoles={['bank_officer', 'admin']}>
                    <div>Admin Console</div>
                  </RequireAuth>
                }
              />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    );

    expect(await screen.findByText(/403 Forbidden/i)).toBeInTheDocument();
    expect(screen.getByText(/Access Denied/i)).toBeInTheDocument();
  });
});
