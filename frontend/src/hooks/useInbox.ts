import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { api } from "@/api/client";
import { useInboxStore } from "@/stores/inboxStore";

export function useInbox(enabled: boolean) {
  const setUnread = useInboxStore((s) => s.setUnread);
  const q = useQuery({
    queryKey: ["inbox"],
    enabled,
    queryFn: async () => {
      const [{ data: tasks }, { data: notifs }] = await Promise.all([
        api.get<{ tasks: { id: string; status: string }[] }>("/api/v1/notifications/inbox"),
        api.get<{ notifications: { read: boolean }[] }>("/api/v1/notifications"),
      ]);
      const open = (tasks.tasks ?? []).filter((t) => t.status === "open").length;
      const unreadN = (notifs.notifications ?? []).filter((n) => !n.read).length;
      return { open, unreadN };
    },
  });
  useEffect(() => {
    if (q.data) setUnread(q.data.open + q.data.unreadN);
  }, [q.data, setUnread]);
  return q;
}
