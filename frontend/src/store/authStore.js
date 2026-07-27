import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { authAPI } from '../services/api';

const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const res = await authAPI.login({ email, password });
        const { access_token, user } = res.data;
        localStorage.setItem('token', access_token);
        set({ user, token: access_token, isAuthenticated: true });
        return user;
      },

      register: async (name, email, password) => {
        const res = await authAPI.register({ name, email, password });
        const { access_token, user } = res.data;
        localStorage.setItem('token', access_token);
        set({ user, token: access_token, isAuthenticated: true });
        return user;
      },

      logout: () => {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        set({ user: null, token: null, isAuthenticated: false });
      },

      updateUser: (user) => set({ user }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ user: state.user, token: state.token, isAuthenticated: state.isAuthenticated }),
    }
  )
);

export default useAuthStore;
