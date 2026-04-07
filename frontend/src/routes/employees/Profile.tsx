import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { api } from "@/api/client";

export default function Profile() {
  const { employeeId } = useParams();
  const q = useQuery({
    queryKey: ["employee", employeeId],
    enabled: Boolean(employeeId),
    queryFn: async () =>
      (await api.get(`/api/v1/employees/${employeeId}`)).data as Record<string, unknown>,
  });
  if (!employeeId) return null;
  return (
    <div className="space-y-4 max-w-3xl">
      <h1 className="text-2xl font-semibold text-primary">Employee profile</h1>
      {q.isLoading && <p className="text-sm text-gray-500">Loading…</p>}
      {q.data && (
        <div className="bg-white rounded border border-gray-100 p-4 space-y-2 text-sm">
          <div>
            <span className="text-gray-500">Code:</span> {String(q.data.employee_code)}
          </div>
          <div>
            <span className="text-gray-500">Status:</span> {String(q.data.status)}
          </div>
          <div>
            <span className="text-gray-500">Personal:</span>
            <pre className="mt-1 text-xs bg-gray-50 p-2 rounded overflow-auto">
              {JSON.stringify(q.data.personal_info_json, null, 2)}
            </pre>
          </div>
          <div>
            <span className="text-gray-500">Documents:</span>
            <pre className="mt-1 text-xs bg-gray-50 p-2 rounded overflow-auto">
              {JSON.stringify(q.data.documents_json, null, 2)}
            </pre>
          </div>
          <div>
            <span className="text-gray-500">Employment history:</span>
            <pre className="mt-1 text-xs bg-gray-50 p-2 rounded overflow-auto">
              {JSON.stringify(q.data.employment_history_json, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
