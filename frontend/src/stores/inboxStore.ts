import { create } from "zustand";

type InboxState = { unread: number; setUnread: (n: number) => void };

export const useInboxStore = create<InboxState>((set) => ({
  unread: 0,
  setUnread: (unread) => set({ unread }),
}));
