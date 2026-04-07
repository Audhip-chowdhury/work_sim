import { create } from "zustand";

type AuthState = {
  idToken: string | null;
  userEmail: string | null;
  userName: string | null;
  devUserId: string | null;
  devUserEmail: string | null;
  devUserName: string | null;
  setSession: (token: string | null, email?: string | null, name?: string | null) => void;
  setDevUser: (id: string | null, email?: string | null, name?: string | null) => void;
  logout: () => void;
};

export const useAuthStore = create<AuthState>((set) => ({
  idToken: null,
  userEmail: null,
  userName: null,
  devUserId: localStorage.getItem("worksim_dev_user_id"),
  devUserEmail: localStorage.getItem("worksim_dev_user_email"),
  devUserName: localStorage.getItem("worksim_dev_user_name"),
  setSession: (idToken, userEmail = null, userName = null) => set({ idToken, userEmail, userName }),
  setDevUser: (devUserId, devUserEmail = null, devUserName = null) => {
    if (devUserId) localStorage.setItem("worksim_dev_user_id", devUserId);
    else localStorage.removeItem("worksim_dev_user_id");
    if (devUserEmail) localStorage.setItem("worksim_dev_user_email", devUserEmail);
    if (devUserName) localStorage.setItem("worksim_dev_user_name", devUserName);
    set({ devUserId, devUserEmail, devUserName });
  },
  logout: () => {
    localStorage.removeItem("worksim_dev_user_id");
    set({ idToken: null, userEmail: null, userName: null, devUserId: null, devUserEmail: null, devUserName: null });
  },
}));
