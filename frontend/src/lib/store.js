import { create } from 'zustand';
import { persist } from 'zustand/middleware';

// Auth Store
export const useAuthStore = create(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      
      setAuth: (user, token) => {
        localStorage.setItem('token', token);
        set({ user, token, isAuthenticated: true });
      },
      
      logout: () => {
        localStorage.removeItem('token');
        set({ user: null, token: null, isAuthenticated: false });
      },
      
      updateUser: (userData) => {
        set((state) => ({ user: { ...state.user, ...userData } }));
      },
    }),
    {
      name: 'auth-storage',
    }
  )
);

// Portfolio Store
export const usePortfolioStore = create((set) => ({
  portfolios: [],
  currentPortfolio: null,
  
  setPortfolios: (portfolios) => set({ portfolios }),
  
  setCurrentPortfolio: (portfolio) => set({ currentPortfolio: portfolio }),
  
  addPortfolio: (portfolio) =>
    set((state) => ({ portfolios: [...state.portfolios, portfolio] })),
  
  updatePortfolio: (id, updates) =>
    set((state) => ({
      portfolios: state.portfolios.map((p) =>
        p.id === id ? { ...p, ...updates } : p
      ),
      currentPortfolio:
        state.currentPortfolio?.id === id
          ? { ...state.currentPortfolio, ...updates }
          : state.currentPortfolio,
    })),
  
  deletePortfolio: (id) =>
    set((state) => ({
      portfolios: state.portfolios.filter((p) => p.id !== id),
      currentPortfolio:
        state.currentPortfolio?.id === id ? null : state.currentPortfolio,
    })),
}));

// UI Store
export const useUIStore = create((set) => ({
  sidebarOpen: true,
  theme: 'light',
  
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  
  setTheme: (theme) => set({ theme }),
}));
