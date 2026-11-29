import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { FarmerProfile, Role, User } from '../types';
import { authApi, AuthUserDTO } from '../services/authApi';
import { setAccessToken } from '../lib/tokenStore';

interface AuthContextType {
  user: User;
  farmer: FarmerProfile;
  role: Role;
  isDemoMode: boolean;
  setDemoMode: (val: boolean) => void;
  updateFarmerAvatar: (url: string | null) => void;
  isAuthenticated: boolean;
  isAuthReady: boolean;
  sessionExpired: boolean;
  login: (role: Role, user?: User) => void;
  logout: () => Promise<void>;
  refreshSession: () => Promise<boolean>;
}

const DEFAULT_FARMER: FarmerProfile = {
  id: 'f-1',
  farmerId: 'FV12345',
  name: 'Ramesh Kumar',
  nameHi: 'रमेश कुमार',
  phone: '+91 98765 43210',
  village: 'Patan',
  district: 'Durg',
  state: 'Chhattisgarh',
  landAreaAcres: 3.0,
  crop: 'Paddy',
  category: 'Small Farmer',
  bankName: 'State Bank of India',
  accountNumberMasked: 'SBIN*******1234',
  kccActive: true,
};

const GUEST_USER: User = {
  id: '',
  name: 'Guest',
  phone: '',
  role: 'guest',
};

function dtoToUser(dto: AuthUserDTO): User {
  return {
    id: String(dto.id),
    name: dto.full_name,
    full_name: dto.full_name,
    phone: dto.mobile || '',
    mobile: dto.mobile,
    email: dto.email,
    role: dto.role,
    bank_id: dto.bank_id,
    preferred_language: dto.preferred_language,
    farmerId: dto.farmer_ref || undefined,
    farmer_ref: dto.farmer_ref,
    is_demo: dto.is_demo,
    mobile_verified: dto.mobile_verified,
    email_verified: dto.email_verified,
  };
}

const AuthContext = createContext<AuthContextType>({
  user: GUEST_USER,
  farmer: DEFAULT_FARMER,
  role: 'guest',
  isDemoMode: false,
  setDemoMode: () => {},
  updateFarmerAvatar: () => {},
  isAuthenticated: false,
  isAuthReady: false,
  sessionExpired: false,
  login: () => {},
  logout: async () => {},
  refreshSession: async () => false,
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User>(GUEST_USER);
  const [role, setRoleState] = useState<Role>('guest');
  const [isDemoMode, setDemoMode] = useState<boolean>(false);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isAuthReady, setIsAuthReady] = useState<boolean>(false);
  const [sessionExpired, setSessionExpired] = useState<boolean>(false);

  const [farmer, setFarmer] = useState<FarmerProfile>(() => {
    try {
      const saved = typeof window !== 'undefined' ? localStorage.getItem('kisanverify_farmer_avatar') : null;
      return saved ? { ...DEFAULT_FARMER, avatarUrl: saved } : DEFAULT_FARMER;
    } catch {
      return DEFAULT_FARMER;
    }
  });

  const applyAuthenticatedUser = useCallback((nextUser: User) => {
    setUser(nextUser);
    setRoleState(nextUser.role);
    setIsAuthenticated(true);
    setDemoMode(Boolean(nextUser.is_demo));
    setSessionExpired(false);

    setFarmer((prev) => ({
      ...prev,
      farmerId: nextUser.farmer_ref || nextUser.farmerId || prev.farmerId,
      name: nextUser.full_name || nextUser.name || prev.name,
      phone: nextUser.mobile || nextUser.phone || prev.phone,
    }));
  }, []);

  const refreshSession = useCallback(async (): Promise<boolean> => {
    try {
      const session = await authApi.refresh();
      setAccessToken(session.access_token);
      applyAuthenticatedUser(dtoToUser(session.user));
      return true;
    } catch {
      setAccessToken(null);
      setUser(GUEST_USER);
      setRoleState('guest');
      setIsAuthenticated(false);
      setDemoMode(false);
      return false;
    }
  }, [applyAuthenticatedUser]);

  // Restore session on initial mount (prevents premature redirect on page refresh)
  useEffect(() => {
    let mounted = true;
    (async () => {
      await refreshSession();
      if (mounted) {
        setIsAuthReady(true);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [refreshSession]);

  // Listen for token expiry emitted by apiClient after failed silent refresh
  useEffect(() => {
    const onExpired = () => {
      setAccessToken(null);
      setIsAuthenticated(false);
      setUser(GUEST_USER);
      setRoleState('guest');
      setDemoMode(false);
      setSessionExpired(true);
    };
    window.addEventListener('kisanverify:auth-expired', onExpired);
    return () => window.removeEventListener('kisanverify:auth-expired', onExpired);
  }, []);

  const updateFarmerAvatar = (url: string | null) => {
    try {
      if (url) {
        localStorage.setItem('kisanverify_farmer_avatar', url);
        setFarmer((prev) => ({ ...prev, avatarUrl: url }));
      } else {
        localStorage.removeItem('kisanverify_farmer_avatar');
        setFarmer((prev) => {
          const next = { ...prev };
          delete next.avatarUrl;
          return next;
        });
      }
    } catch {
      if (url) {
        setFarmer((prev) => ({ ...prev, avatarUrl: url }));
      }
    }
  };

  const login = (newRole: Role, newUser?: User) => {
    if (newUser) {
      applyAuthenticatedUser(newUser);
    } else {
      setRoleState(newRole);
      setIsAuthenticated(true);
    }
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // Clear local state even if backend call fails
    } finally {
      setAccessToken(null);
      setIsAuthenticated(false);
      setUser(GUEST_USER);
      setRoleState('guest');
      setDemoMode(false);
      setSessionExpired(false);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        farmer,
        role,
        isDemoMode,
        setDemoMode,
        updateFarmerAvatar,
        isAuthenticated,
        isAuthReady,
        sessionExpired,
        login,
        logout,
        refreshSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
