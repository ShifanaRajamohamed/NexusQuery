import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import axios, { type AxiosInstance, type InternalAxiosRequestConfig } from 'axios';
import { type Department, type User, extractApiError } from '../types/api';

export const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) || '';

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (usernameOrEmail: string, password: string) => Promise<void>;
  register: (username: string, email: string, dept: Department, password: string) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  logout: () => Promise<void>;
  api: AxiosInstance;
}

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const apiInstance = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
});

let activeRefreshPromise: Promise<void> | null = null;

export async function refreshSessionOnce(): Promise<void> {
  if (!activeRefreshPromise) {
    activeRefreshPromise = axios
      .post(`${API_BASE_URL}/api/auth/refresh`, null, { withCredentials: true })
      .then(() => undefined)
      .finally(() => {
        activeRefreshPromise = null;
      });
  }
  return activeRefreshPromise;
}

const AUTH_NO_RETRY_PATHS = [
  '/api/auth/login',
  '/api/auth/register',
  '/api/auth/refresh',
  '/api/auth/logout',
];

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const clearClientSession = useCallback(() => {
    setUser(null);
    setLoading(false);
  }, []);

  const logout = useCallback(async () => {
    try {
      await axios.post(`${API_BASE_URL}/api/auth/logout`, null, { withCredentials: true });
    } catch {
      // Ignore network errors on logout cleanup
    } finally {
      clearClientSession();
    }
  }, [clearClientSession]);

  const fetchUserProfile = useCallback(async () => {
    try {
      const response = await apiInstance.get<User>('/api/auth/me');
      setUser(response.data);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Clean up any legacy localStorage tokens from earlier versions.
    localStorage.removeItem('nexus_token');
    localStorage.removeItem('nexus_refresh_token');

    const interceptorId = apiInstance.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config as RetryableRequestConfig | undefined;
        const requestUrl = originalRequest?.url ?? '';
        const shouldSkipRefresh = AUTH_NO_RETRY_PATHS.some((path) => requestUrl.includes(path));

        if (
          error.response?.status === 401 &&
          originalRequest &&
          !originalRequest._retry &&
          !shouldSkipRefresh
        ) {
          originalRequest._retry = true;
          try {
            await refreshSessionOnce();
            return apiInstance(originalRequest);
          } catch (refreshError) {
            clearClientSession();
            return Promise.reject(refreshError);
          }
        }
        return Promise.reject(error);
      }
    );

    fetchUserProfile();

    return () => {
      apiInstance.interceptors.response.eject(interceptorId);
    };
  }, [fetchUserProfile, clearClientSession]);

  const login = async (usernameOrEmail: string, password: string) => {
    try {
      await apiInstance.post('/api/auth/login', {
        username_or_email: usernameOrEmail,
        password,
      });
      await fetchUserProfile();
    } catch (err) {
      throw new Error(extractApiError(err, 'Login failed'));
    }
  };

  const register = async (username: string, email: string, dept: Department, password: string) => {
    try {
      await apiInstance.post('/api/auth/register', {
        username,
        email,
        password,
        department: dept,
      });
    } catch (err) {
      throw new Error(extractApiError(err, 'Registration failed'));
    }
  };

  const changePassword = async (currentPassword: string, newPassword: string) => {
    try {
      await apiInstance.post('/api/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
    } catch (err) {
      throw new Error(extractApiError(err, 'Failed to update password'));
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, changePassword, logout, api: apiInstance }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
