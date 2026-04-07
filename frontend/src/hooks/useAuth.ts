import { useAuthStore } from "@/stores/authStore";

export function useAuth() {
  const idToken = useAuthStore((s) => s.idToken);
  const devUserId = useAuthStore((s) => s.devUserId);
  const isAuthed = Boolean(idToken || devUserId);
  return { isAuthed, idToken, devUserId };
}
