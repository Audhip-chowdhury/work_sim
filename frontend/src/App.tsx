import { useEffect } from "react";
import { Navigate, Outlet, Route, Routes, useNavigate } from "react-router-dom";
import { Shell } from "@/components/layout/Shell";
import { useAuth } from "@/hooks/useAuth";
import { useInbox } from "@/hooks/useInbox";
import { useTenant } from "@/hooks/useTenant";
import Compliance from "@/routes/Compliance";
import Home from "@/routes/Home";
import Inbox from "@/routes/Inbox";
import Login from "@/routes/Login";
import OrgSetup from "@/routes/admin/OrgSetup";
import TenantConfig from "@/routes/admin/TenantConfig";
import UserManagement from "@/routes/admin/UserManagement";
import Jobs from "@/routes/employee-portal/Jobs";
import MyLeave from "@/routes/employee-portal/MyLeave";
import Directory from "@/routes/employees/Directory";
import Lifecycle from "@/routes/employees/Lifecycle";
import Profile from "@/routes/employees/Profile";
import LeaveCalendar from "@/routes/leave/Calendar";
import LeavePolicies from "@/routes/leave/Policies";
import LeaveRequests from "@/routes/leave/Requests";
import Interviews from "@/routes/recruitment/Interviews";
import Offers from "@/routes/recruitment/Offers";
import Pipeline from "@/routes/recruitment/Pipeline";
import RecruitmentHub from "@/routes/recruitment/RecruitmentHub";
import Requisitions from "@/routes/recruitment/Requisitions";

function AppLayout() {
  const { isAuthed } = useAuth();
  const { activeTenantId } = useTenant();
  const nav = useNavigate();
  useInbox(Boolean(isAuthed && activeTenantId));

  useEffect(() => {
    if (!isAuthed) nav("/login");
  }, [isAuthed, nav]);

  if (!isAuthed) return null;
  // Shell always renders so TopBar mounts, fetches /tenants/mine, and auto-sets activeTenantId.
  if (!activeTenantId) {
    return (
      <Shell>
        <div className="p-8">
          <p className="text-sm text-gray-600">
            Pick a tenant from the header. The first available tenant is selected automatically once your memberships load.
          </p>
        </div>
      </Shell>
    );
  }
  return (
    <Shell>
      <Outlet />
    </Shell>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<AppLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/employees" element={<Directory />} />
        <Route path="/employees/:employeeId" element={<Profile />} />
        <Route path="/admin/tenant" element={<TenantConfig />} />
        <Route path="/admin/org" element={<OrgSetup />} />
        <Route path="/admin/users" element={<UserManagement />} />
        <Route path="/recruitment" element={<RecruitmentHub />}>
          <Route index element={<Navigate to="requisitions" replace />} />
          <Route path="requisitions" element={<Requisitions />} />
          <Route path="pipeline" element={<Pipeline />} />
          <Route path="interviews" element={<Interviews />} />
          <Route path="offers" element={<Offers />} />
        </Route>
        <Route path="/me/jobs" element={<Jobs />} />
        <Route path="/leave" element={<LeaveRequests />} />
        <Route path="/leave/calendar" element={<LeaveCalendar />} />
        <Route path="/leave/policies" element={<LeavePolicies />} />
        <Route path="/me/leave" element={<MyLeave />} />
        <Route path="/lifecycle" element={<Lifecycle />} />
        <Route path="/compliance" element={<Compliance />} />
        <Route path="/inbox" element={<Inbox />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
