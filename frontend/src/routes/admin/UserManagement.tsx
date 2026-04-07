import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function UserManagement() {
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState("employee");
  const users = useQuery({
    queryKey: ["users"],
    queryFn: async () => (await api.get<{ users: { id: string; email: string; name: string }[] }>("/api/v1/users")).data,
  });
  const m = useMutation({
    mutationFn: () => api.post("/api/v1/users", { email, name, role }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["users"] });
      setEmail("");
      setName("");
    },
  });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-primary">User management</h1>
      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-white border border-gray-100 rounded p-4 space-y-2 text-sm">
          <h2 className="font-medium">Invite user</h2>
          <input
            className="w-full border rounded px-2 py-2"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <input
            className="w-full border rounded px-2 py-2"
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <select className="w-full border rounded px-2 py-2" value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="employee">employee</option>
            <option value="hr_ops">hr_ops</option>
            <option value="talent_acquisition">talent_acquisition</option>
            <option value="tenant_admin">tenant_admin</option>
          </select>
          <button
            type="button"
            className="px-4 py-2 bg-primary text-white rounded"
            onClick={() => m.mutate()}
            disabled={!email || !name}
          >
            Add
          </button>
        </div>
        <div className="bg-white border border-gray-100 rounded p-4">
          <h2 className="font-medium mb-2">Members</h2>
          <ul className="text-sm space-y-1">
            {(users.data?.users ?? []).map((u) => (
              <li key={u.id}>
                {u.name} — {u.email}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
