import { ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

export function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-screen w-full overflow-hidden">
      <Sidebar role={null} />
      <div className="flex-1 flex flex-col min-h-0 min-w-0 overflow-hidden">
        <TopBar />
        <main className="flex-1 min-h-0 min-w-0 overflow-hidden flex flex-col p-6">{children}</main>
      </div>
    </div>
  );
}
