import { signInWithPopup } from "firebase/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { auth, googleProvider } from "@/lib/firebase";
import { useAuthStore } from "@/stores/authStore";

export default function Login() {
  const nav = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const setDevUser = useAuthStore((s) => s.setDevUser);
  const [devId, setDevId] = useState("");
  const [devEmail, setDevEmail] = useState("");

  async function onGoogle() {
    if (!auth) {
      alert("Configure Firebase env vars or use dev login.");
      return;
    }
    const cred = await signInWithPopup(auth, googleProvider);
    const token = await cred.user.getIdToken();
    setSession(token, cred.user.email, cred.user.displayName);
    nav("/");
  }

  function onDev() {
    if (!devId) return;
    setDevUser(devId, devEmail || undefined, "Dev user");
    setSession(null);
    nav("/");
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8F9FA]">
      <div className="bg-white shadow rounded-lg p-8 w-full max-w-md space-y-4 border border-gray-100">
        <h1 className="text-2xl font-semibold text-primary">WorkSim</h1>
        <p className="text-sm text-gray-600">Sign in to practice HR workflows.</p>
        {auth && (
          <button
            type="button"
            onClick={() => void onGoogle()}
            className="w-full py-2 rounded bg-primary text-white text-sm font-medium"
          >
            Continue with Google
          </button>
        )}
        <div className="border-t pt-4 space-y-2">
          <p className="text-xs text-gray-500">Developer login (matches backend DEBUG_AUTH)</p>
          <input
            className="w-full border rounded px-3 py-2 text-sm"
            placeholder="User UUID (from seed)"
            value={devId}
            onChange={(e) => setDevId(e.target.value)}
          />
          <input
            className="w-full border rounded px-3 py-2 text-sm"
            placeholder="Email (optional)"
            value={devEmail}
            onChange={(e) => setDevEmail(e.target.value)}
          />
          <button
            type="button"
            className="w-full py-2 rounded border border-primary text-primary text-sm"
            onClick={onDev}
          >
            Dev sign-in
          </button>
        </div>
      </div>
    </div>
  );
}
