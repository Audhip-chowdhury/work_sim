import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function MyLeave() {
  const qc = useQueryClient();
  const employees = useQuery({
    queryKey: ["employees"],
    queryFn: async () =>
      (await api.get<{ employees: { id: string; employee_code: string }[] }>("/api/v1/employees")).data,
  });
  const balances = useQuery({
    queryKey: ["leave-balances"],
    queryFn: async () =>
      (await api.get<{ balances: { type: string; balance: number }[] }>("/api/v1/leave/balances")).data,
  });
  const [empId, setEmpId] = useState("");
  const [start, setStart] = useState("2026-04-10");
  const [end, setEnd] = useState("2026-04-12");
  const m = useMutation({
    mutationFn: () =>
      api.post("/api/v1/leave/requests", {
        employee_id: empId,
        type: "casual",
        start_date: start,
        end_date: end,
        reason: "Personal",
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave-requests"] }),
  });

  return (
    <div className="space-y-6 max-w-lg">
      <h1 className="text-2xl font-semibold text-primary">My leave</h1>
      <div className="bg-white border border-gray-100 rounded p-4">
        <h2 className="font-medium mb-2">Balances</h2>
        <ul className="text-sm space-y-1">
          {(balances.data?.balances ?? []).map((b) => (
            <li key={b.type}>
              {b.type}: {b.balance}
            </li>
          ))}
        </ul>
      </div>
      <div className="bg-white border border-gray-100 rounded p-4 space-y-2 text-sm">
        <h2 className="font-medium">New request</h2>
        <select className="w-full border rounded px-2 py-2" value={empId} onChange={(e) => setEmpId(e.target.value)}>
          <option value="">Employee record</option>
          {(employees.data?.employees ?? []).map((e) => (
            <option key={e.id} value={e.id}>
              {e.employee_code}
            </option>
          ))}
        </select>
        <input type="date" className="w-full border rounded px-2 py-2" value={start} onChange={(e) => setStart(e.target.value)} />
        <input type="date" className="w-full border rounded px-2 py-2" value={end} onChange={(e) => setEnd(e.target.value)} />
        <button type="button" className="px-4 py-2 bg-primary text-white rounded" onClick={() => m.mutate()} disabled={!empId}>
          Submit
        </button>
      </div>
    </div>
  );
}
