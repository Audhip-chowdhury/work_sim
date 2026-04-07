import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function LeaveRequests() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["leave-requests"],
    queryFn: async () =>
      (await api.get<{ requests: { id: string; status: string; employee_id: string; type: string }[] }>(
        "/api/v1/leave/requests",
      )).data,
  });
  const approve = useMutation({
    mutationFn: (id: string) =>
      api.post(`/api/v1/leave/requests/${id}/approve`, { approver_comment: "OK" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave-requests"] }),
  });
  const reject = useMutation({
    mutationFn: (id: string) =>
      api.post(`/api/v1/leave/requests/${id}/reject`, { approver_comment: "No" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave-requests"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Leave requests</h1>
      <div className="bg-white border border-gray-100 rounded overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left">
            <tr>
              <th className="p-3">Type</th>
              <th className="p-3">Status</th>
              <th className="p-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(q.data?.requests ?? []).map((r) => (
              <tr key={r.id} className="border-t border-gray-100">
                <td className="p-3">{r.type}</td>
                <td className="p-3">{r.status}</td>
                <td className="p-3 space-x-2">
                  {r.status === "pending" && (
                    <>
                      <button
                        type="button"
                        className="text-secondary"
                        onClick={() => approve.mutate(r.id)}
                      >
                        Approve
                      </button>
                      <button type="button" className="text-danger" onClick={() => reject.mutate(r.id)}>
                        Reject
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
