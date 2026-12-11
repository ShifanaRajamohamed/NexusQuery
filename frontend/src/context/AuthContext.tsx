import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import axios, { type AxiosInstance, type InternalAxiosRequestConfig } from 'axios';
import { type Department, type User, extractApiError } from '../types/api';

export const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) || '';

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (usernameOrEmail: string, password: string) => Promise<void>;
  register: (username: string, email: string, dept: Department, password: string) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  logout: () => void;
  api: AxiosInstance;
}

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const apiInstance = axios.create({
  baseURL: API_BASE_URL,
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('nexus_token'));
  const [loading, setLoading] = useState<boolean>(true);

  const logout = useCallback(() => {
    setToken(null);
    localStorage.removeItem('nexus_token');
    localStorage.removeItem('nexus_refresh_token');
    delete apiInstance.defaults.headers.common['Authorization'];
    setUser(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    const interceptorId = apiInstance.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config as RetryableRequestConfig | undefined;
        if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
          originalRequest._retry = true;
          const refreshToken = localStorage.getItem('nexus_refresh_token');
          if (refreshToken) {
            try {
              const res = await axios.post(`${API_BASE_URL}/api/auth/refresh`, {
                refresh_token: refreshToken,
              });
              const newAccess = res.data.access_token as string;
              const newRefresh = res.data.refresh_token as string | undefined;
              localStorage.setItem('nexus_token', newAccess);
              if (newRefresh) {
                localStorage.setItem('nexus_refresh_token', newRefresh);
              }
              setToken(newAccess);
              originalRequest.headers.set('Authorization', `Bearer ${newAccess}`);
              return apiInstance(originalRequest);
            } catch {
              logout();
            }
          } else {
            logout();
          }
        }
        return Promise.reject(error);
      }
    );

    return () => {
      apiInstance.interceptors.response.eject(interceptorId);
    };
  }, [logout]);

  useEffect(() => {
    let active = true;
    const loadProfile = async () => {
      if (!token) {
        delete apiInstance.defaults.headers.common['Authorization'];
        setUser(null);
        setLoading(false);
        return;
      }
      localStorage.setItem('nexus_token', token);
      apiInstance.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      try {
        const response = await apiInstance.get<User>('/api/auth/me');
        if (active) {
          setUser(response.data);
        }
      } catch {
        if (active) {
          logout();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    loadProfile();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = async (usernameOrEmail: string, password: string) => {
    try {
      const response = await apiInstance.post('/api/auth/login', {
        username_or_email: usernameOrEmail,
        password,
      });
      const accessToken = response.data.access_token as string;
      const refreshToken = response.data.refresh_token as string | undefined;
      localStorage.setItem('nexus_token', accessToken);
      if (refreshToken) {
        localStorage.setItem('nexus_refresh_token', refreshToken);
      }
      apiInstance.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`;
      setToken(accessToken);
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
    <AuthContext.Provider value={{ user, token, loading, login, register, changePassword, logout, api: apiInstance }}>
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
