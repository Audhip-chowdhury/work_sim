import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api } from "@/api/client";

export default function Interviews() {
  const qc = useQueryClient();
  const apps = useQuery({
    queryKey: ["applications"],
    queryFn: async () =>
      (await api.get<{ applications: { id: string; stage: string }[] }>("/api/v1/recruitment/applications")).data,
  });
  const [selectedApp, setSelectedApp] = useState("");
  const schedule = useMutation({
    mutationFn: (start: string) =>
      api.post(`/api/v1/recruitment/applications/${selectedApp}/interviews`, {
        scheduled_at: start,
        format: "video",
        panel_json: [],
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["applications"] }),
  });

  const events = useMemo(
    () => [],
    // MVP: would map interviews from API
    [],
  );

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Interviews</h1>
      <div className="bg-white border border-gray-100 rounded p-4 grid md:grid-cols-2 gap-4">
        <div className="space-y-2 text-sm">
          <label className="block">
            Application
            <select
              className="mt-1 w-full border rounded px-2 py-2"
              value={selectedApp}
              onChange={(e) => setSelectedApp(e.target.value)}
            >
              <option value="">Select</option>
              {(apps.data?.applications ?? []).map((a) => (
                <option key={a.id} value={a.id}>
                  {a.id.slice(0, 8)} — {a.stage}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="px-3 py-2 bg-secondary text-white rounded text-sm"
            disabled={!selectedApp}
            onClick={() => schedule.mutate(new Date().toISOString())}
          >
            Schedule now
          </button>
        </div>
        <div className="min-h-[320px]">
          <FullCalendar
            plugins={[dayGridPlugin, interactionPlugin]}
            initialView="dayGridMonth"
            height="auto"
            events={events}
            dateClick={(info) => selectedApp && schedule.mutate(info.dateStr + "T15:00:00")}
          />
        </div>
      </div>
    </div>
  );
}
