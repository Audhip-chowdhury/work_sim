import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function Home() {
  const emp = useQuery({
    queryKey: ["employees", "count"],
    queryFn: async () => (await api.get<{ employees: unknown[] }>("/api/v1/employees")).data,
  });

  const leave = useQuery({
    queryKey: ["leave", "pending"],
    queryFn: async () => (await api.get<{ requests: { status: string }[] }>("/api/v1/leave/requests")).data,
  });

  const pendingLeave =
    leave.data?.requests.filter((r) => r.status === "pending").length ?? "…";

  return (
    <div className="space-y-6 flex-1 min-h-0 overflow-y-auto">
      <h1 className="text-2xl font-semibold text-primary">Home</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-4 border border-gray-100">
          <div className="text-sm text-gray-500">Employees</div>
          <div className="text-2xl font-semibold">{emp.data?.employees.length ?? "…"}</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4 border border-gray-100">
          <div className="text-sm text-gray-500">Pending leave</div>
          <div className="text-2xl font-semibold">{pendingLeave}</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4 border border-gray-100">
          <div className="text-sm text-gray-500">My score</div>
          <div className="text-2xl font-semibold text-gray-400">—</div>
          <p className="text-xs text-gray-400 mt-1">Hidden until certification review</p>
        </div>
        <div className="bg-white rounded-lg shadow p-4 border border-gray-100">
          <div className="text-sm text-gray-500">Certification</div>
          <div className="text-2xl font-semibold text-gray-400">MVP</div>
        </div>
      </div>
    </div>
  );
}
