import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";

export default function LeaveCalendar() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Team leave calendar</h1>
      <div className="bg-white border border-gray-100 rounded p-4">
        <FullCalendar plugins={[dayGridPlugin]} initialView="dayGridMonth" height="auto" events={[]} />
        <p className="text-xs text-gray-500 mt-2">
          Wire events from approved leave in a follow-up (API aggregation).
        </p>
      </div>
    </div>
  );
}
