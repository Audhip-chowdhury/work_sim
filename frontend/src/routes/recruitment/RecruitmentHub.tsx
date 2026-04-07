import { NavLink, Outlet } from "react-router-dom";

export default function RecruitmentHub() {
  const linkCls = ({ isActive }: { isActive: boolean }) =>
    `text-sm px-3 py-2 rounded ${isActive ? "bg-primary text-white" : "text-primary border border-primary"}`;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Recruitment</h1>
      <nav className="flex flex-wrap gap-2">
        <NavLink to="/recruitment/requisitions" className={linkCls}>
          Requisitions
        </NavLink>
        <NavLink to="/recruitment/pipeline" className={linkCls}>
          Pipeline
        </NavLink>
        <NavLink to="/recruitment/interviews" className={linkCls}>
          Interviews
        </NavLink>
        <NavLink to="/recruitment/offers" className={linkCls}>
          Offers
        </NavLink>
      </nav>
      <Outlet />
    </div>
  );
}
