import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function Lifecycle() {
  const qc = useQueryClient();
  const [employeeId, setEmployeeId] = useState("");
  const [eventType, setEventType] = useState("transfer");
  const emp = useQuery({
    queryKey: ["employees"],
    queryFn: async () => (await api.get<{ employees: { id: string; employee_code: string }[] }>("/api/v1/employees")).data,
  });

  const m = useMutation({
    mutationFn: async () =>
      api.post(`/api/v1/lifecycle/${employeeId}`, {
        event_type: eventType,
        payload_json: eventType === "promote" ? { new_job_id: "" } : {},
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["employees"] }),
  });

  return (
    <div className="space-y-4 max-w-xl">
      <h1 className="text-2xl font-semibold text-primary">Lifecycle events</h1>
      <div className="bg-white border border-gray-100 rounded p-4 space-y-3 text-sm">
        <label className="block">
          Employee
          <select
            className="mt-1 w-full border rounded px-2 py-2"
            value={employeeId}
            onChange={(e) => setEmployeeId(e.target.value)}
          >
            <option value="">Select</option>
            {(emp.data?.employees ?? []).map((e) => (
              <option key={e.id} value={e.id}>
                {e.employee_code}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          Event
          <select
            className="mt-1 w-full border rounded px-2 py-2"
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
          >
            <option value="onboard">Onboard</option>
            <option value="transfer">Transfer</option>
            <option value="promote">Promote</option>
            <option value="terminate">Terminate</option>
          </select>
        </label>
        <button
          type="button"
          className="px-4 py-2 rounded bg-primary text-white text-sm"
          disabled={!employeeId || m.isPending}
          onClick={() => m.mutate()}
        >
          Submit
        </button>
        {m.isError && <p className="text-danger text-sm">Failed</p>}
        {m.isSuccess && <p className="text-secondary text-sm">Recorded</p>}
      </div>
    </div>
  );
}
