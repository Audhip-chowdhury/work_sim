import {
  Background,
  BackgroundVariant,
  Controls,
  type Edge,
  Handle,
  MarkerType,
  MiniMap,
  type Node,
  type NodeTypes,
  Panel,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import { toJpeg } from "html-to-image";
import { jsPDF } from "jspdf";
import {
  Building2,
  ChevronDown,
  ChevronRight,
  FileDown,
  FileImage,
  Link2,
  Link2Off,
  Lock,
  Pencil,
  Plus,
  Trash2,
  Unlock,
  Users,
  X,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/api/client";
import { useTenantStore } from "@/stores/tenantStore";

function formatApiError(e: unknown): string {
  if (axios.isAxiosError(e)) {
    const d = e.response?.data as { detail?: unknown } | undefined;
    if (typeof d?.detail === "string") return d.detail;
    if (Array.isArray(d?.detail)) {
      const parts = d.detail.map((x: { msg?: string }) => x.msg).filter(Boolean);
      if (parts.length) return parts.join("; ");
    }
  }
  return e instanceof Error ? e.message : "Request failed";
}

type PositionCreatePayload = {
  title: string;
  grade_level: number;
  department_id: string | null;
  reports_to_id: string | null;
  description: string | null;
};

function slugDate(): string {
  return new Date().toISOString().slice(0, 10);
}

/** Capture the graph viewport, fit to content, return high-quality JPEG data URL. */
async function captureOrgChartViewport(
  rootEl: HTMLElement | null,
  fitView: (opts?: { padding?: number; duration?: number; maxZoom?: number }) => Promise<boolean>,
): Promise<string | null> {
  if (!rootEl) return null;
  const viewport = rootEl.querySelector(".react-flow__viewport") as HTMLElement | null;
  if (!viewport) return null;
  await fitView({ padding: 0.14, duration: 380, maxZoom: 1.35 });
  await new Promise((r) => setTimeout(r, 420));
  return toJpeg(viewport, {
    quality: 0.94,
    pixelRatio: 2.25,
    backgroundColor: "#f8fafc",
    cacheBust: true,
  });
}

function downloadJpegDataUrl(dataUrl: string, filename: string) {
  const a = document.createElement("a");
  a.href = dataUrl;
  a.download = filename;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function buildProfessionalPdf(dataUrl: string, orgName: string, subtitle: string) {
  const pdf = new jsPDF({ orientation: "landscape", unit: "mm", format: "a4" });
  const pageW = pdf.internal.pageSize.getWidth();
  const pageH = pdf.internal.pageSize.getHeight();
  const margin = 12;
  const headerH = 24;

  pdf.setFillColor(15, 23, 42);
  pdf.rect(0, 0, pageW, headerH, "F");
  pdf.setDrawColor(51, 65, 85);
  pdf.setLineWidth(0.3);
  pdf.line(0, headerH, pageW, headerH);

  pdf.setTextColor(255, 255, 255);
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(15);
  pdf.text(orgName || "Organization", margin, 12);

  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9);
  pdf.setTextColor(148, 163, 184);
  pdf.text(subtitle, margin, 19);

  const dateStr = new Date().toLocaleDateString(undefined, {
    weekday: "short",
    year: "numeric",
    month: "short",
    day: "numeric",
  });
  pdf.text(dateStr, pageW - margin, 12, { align: "right" });

  const img = new Image();
  img.src = dataUrl;
  return new Promise<void>((resolve, reject) => {
    img.onload = () => {
      const contentTop = headerH + 10;
      const contentBottomPad = 10;
      const contentH = pageH - contentTop - contentBottomPad;
      const contentW = pageW - 2 * margin;
      const ratio = Math.min(contentW / img.width, contentH / img.height);
      const w = img.width * ratio;
      const h = img.height * ratio;
      const x = margin + (contentW - w) / 2;
      const y = contentTop + (contentH - h) / 2;
      pdf.addImage(dataUrl, "JPEG", x, y, w, h);
      pdf.setFontSize(8);
      pdf.setTextColor(100, 116, 139);
      pdf.text(
        "Solid lines: reporting structure  ·  Dashed lines: works-with relationships",
        pageW / 2,
        pageH - 5,
        { align: "center" },
      );
      pdf.save(`org-chart-${slugDate()}.pdf`);
      resolve();
    };
    img.onerror = () => reject(new Error("Could not load chart image for PDF"));
  });
}

// ─── Types ───────────────────────────────────────────────────────────────────

interface Department {
  id: string;
  name: string;
  parent_id: string | null;
  level: number;
}

interface OrgPosition {
  id: string;
  title: string;
  grade_level?: number;
  department_id: string | null;
  reports_to_id: string | null;
  description: string | null;
}

function gradeOf(p: OrgPosition): number {
  const g = p.grade_level;
  return typeof g === "number" && g >= 1 && g <= 5 ? g : 3;
}

interface OrgCollaboration {
  id: string;
  from_position_id: string;
  to_position_id: string;
}

// ─── Department colour palette ────────────────────────────────────────────────

const DEPT_COLOURS = [
  { bg: "#EFF6FF", border: "#BFDBFE", header: "#1D4ED8" },
  { bg: "#F0FDF4", border: "#BBF7D0", header: "#15803D" },
  { bg: "#FFF7ED", border: "#FED7AA", header: "#C2410C" },
  { bg: "#FDF4FF", border: "#E9D5FF", header: "#7E22CE" },
  { bg: "#FFFBEB", border: "#FDE68A", header: "#B45309" },
  { bg: "#F0F9FF", border: "#BAE6FD", header: "#0369A1" },
  { bg: "#FFF1F2", border: "#FECDD3", header: "#BE123C" },
  { bg: "#F0FDFA", border: "#99F6E4", header: "#0F766E" },
];

function deptColour(index: number) {
  return DEPT_COLOURS[index % DEPT_COLOURS.length];
}

const NODE_W = 190;
const NODE_H = 72;
const GROUP_PADDING = 56;
const GROUP_GAP = 24;

// ─── Custom node: Department group ───────────────────────────────────────────

function DeptGroupNode({ data }: { data: { label: string; colour: { bg: string; border: string; header: string } } }) {
  return (
    <div
      className="rounded-xl shadow-sm rounded-b-xl"
      style={{
        width: "100%",
        height: "100%",
        background: data.colour.bg,
        border: `2px solid ${data.colour.border}`,
        overflow: "visible",
      }}
    >
      <div
        className="px-3 py-2 flex items-center gap-2 text-xs font-semibold tracking-wide rounded-t-[10px]"
        style={{ background: data.colour.header, color: "#fff" }}
      >
        <Building2 size={12} />
        {data.label}
      </div>
    </div>
  );
}

// ─── Custom node: Position card ───────────────────────────────────────────────

function PositionNode({
  data,
}: {
  data: { label: string; description: string | null; gradeLevel: number };
}) {
  return (
    <div className="relative bg-white rounded-lg border border-gray-200 shadow px-4 py-3 min-w-[140px] max-w-[200px] hover:shadow-md transition-shadow">
      {/* Top: outgoing (reports-to source exits upward toward manager above) */}
      <Handle type="source" position={Position.Top} id="ts" className="!bg-indigo-500 !w-2.5 !h-2.5 !border-2 !border-white !left-[40%]" />
      {/* Bottom: incoming (reports-to target enters from below – subordinate arrives here) */}
      <Handle type="target" position={Position.Bottom} id="bt" className="!bg-indigo-500 !w-2.5 !h-2.5 !border-2 !border-white !left-[60%]" />
      <Handle type="source" position={Position.Right} id="r" className="!bg-emerald-500 !w-2 !h-2 !border !border-white" />
      <Handle type="target" position={Position.Left} id="l" className="!bg-emerald-500 !w-2 !h-2 !border !border-white" />
      <div className="flex items-center justify-between gap-2 mb-1">
        <div className="flex items-center gap-2 min-w-0">
          <Users size={13} className="text-indigo-500 shrink-0" />
          <span className="text-sm font-semibold text-gray-800 leading-tight truncate">{data.label}</span>
        </div>
        <span className="shrink-0 text-[10px] font-bold px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-700">
          G{data.gradeLevel}
        </span>
      </div>
      {data.description && (
        <p className="text-xs text-gray-500 leading-tight line-clamp-2 mt-1">{data.description}</p>
      )}
    </div>
  );
}

const nodeTypes: NodeTypes = {
  deptGroup: DeptGroupNode,
  position: PositionNode,
};

/** X positions for N items of width itemW with gap, centered around 0. */
function centerRowOrigins(count: number, itemW: number, gap: number): number[] {
  if (count <= 0) return [];
  const total = count * itemW + (count - 1) * gap;
  const left = -total / 2;
  return Array.from({ length: count }, (_, i) => left + i * (itemW + gap));
}

/** Left X origins for a row of items inside a container of width containerW. */
function rowLeftOriginsInContainer(
  count: number,
  itemW: number,
  gap: number,
  containerW: number,
): number[] {
  if (count <= 0) return [];
  const rowW = count * itemW + (count - 1) * gap;
  const left = Math.max(0, (containerW - rowW) / 2);
  return Array.from({ length: count }, (_, i) => left + i * (itemW + gap));
}

/** Split positions into rows by grade (1 top … 5 bottom); within same grade, sort by title. */
function positionsByGradeRows(deptPos: OrgPosition[]): OrgPosition[][] {
  const grades = [...new Set(deptPos.map((p) => gradeOf(p)))].sort((a, b) => a - b);
  return grades.map((g) =>
    deptPos.filter((p) => gradeOf(p) === g).sort((a, b) => a.title.localeCompare(b.title)),
  );
}

const EDGE_MARKER = { type: MarkerType.ArrowClosed, width: 20, height: 20 };

const NODE_Z_DEPT = 4;
const NODE_Z_POSITION = 6;
/** Above position cards so strokes and arrow markers stay visible (not painted under opaque nodes). */
const EDGE_Z_REPORT = 12;
const EDGE_Z_COLLAB = 13;
/** Spreads parallel “reports to” segments so step edges fan out and cross less. */
const REPORT_EDGE_OFFSET_STEP = 22;

/** Absolute center (approx.) of a node for ordering parallel edges; sums parent group position. */
function nodeCenterInGraph(nodes: Node[], nodeId: string): { x: number; y: number } {
  const n = nodes.find((nn) => nn.id === nodeId);
  if (!n) return { x: 0, y: 0 };
  let x = n.position.x + NODE_W / 2;
  let y = n.position.y + NODE_H / 2;
  let cur: Node | undefined = n;
  while (cur?.parentId) {
    const p = nodes.find((nn) => nn.id === cur!.parentId);
    if (!p) break;
    x += p.position.x;
    y += p.position.y;
    cur = p;
  }
  return { x, y };
}

// ─── Layout: C-Suite centered, departments row centered, positions centered in each dept ───

function buildGraph(
  departments: Department[],
  positions: OrgPosition[],
  collaborations: OrgCollaboration[],
  showCollabEdges: boolean,
): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = [];
  const edges: Edge[] = [];

  const deptColourMap = new Map<string, (typeof DEPT_COLOURS)[number]>();
  departments.forEach((d, i) => deptColourMap.set(d.id, deptColour(i)));

  const csuite = positions.filter((p) => !p.department_id && gradeOf(p) <= 2);
  const noDeptList = positions.filter((p) => !p.department_id && gradeOf(p) >= 3);

  const GAP_X_SUITE = 36;
  let suiteY = 28;
  let suiteBottom = 0;
  const csuiteRows = positionsByGradeRows(csuite);
  for (const row of csuiteRows) {
    const xs = centerRowOrigins(row.length, NODE_W, GAP_X_SUITE);
    row.forEach((pos, i) => {
      nodes.push({
        id: `pos-${pos.id}`,
        type: "position",
        position: { x: xs[i] ?? 0, y: suiteY },
        data: {
          label: pos.title,
          description: pos.description,
          gradeLevel: gradeOf(pos),
        },
        draggable: true,
        zIndex: NODE_Z_POSITION,
      });
    });
    suiteBottom = suiteY + NODE_H;
    suiteY = suiteBottom + GROUP_GAP + 8;
  }

  const deptRowY = csuite.length > 0 ? suiteBottom + 72 : 40;
  const deptGap = 40;
  const GAP_X_DEPT = 28;

  type DeptLayout = {
    dept: Department;
    deptPos: OrgPosition[];
    w: number;
    h: number;
  };

  const layouts: DeptLayout[] = [];
  for (const dept of departments) {
    const deptPos = positions.filter((p) => p.department_id === dept.id);
    const rows = positionsByGradeRows(deptPos);
    const rowWidths = rows.map((r) => r.length * NODE_W + Math.max(0, r.length - 1) * GAP_X_DEPT);
    const maxRowW = Math.max(NODE_W, ...rowWidths, 0);
    const w = Math.max(236, maxRowW + 48);
    const rowCount = Math.max(1, rows.length);
    const h =
      GROUP_PADDING + rowCount * NODE_H + Math.max(0, rowCount - 1) * (GROUP_GAP + 8) + GROUP_GAP + 16;
    layouts.push({ dept, deptPos, w, h });
  }

  const totalDeptRow =
    layouts.reduce((s, L) => s + L.w, 0) + (layouts.length > 0 ? (layouts.length - 1) * deptGap : 0);
  let deptLeft = -totalDeptRow / 2;
  const gradeYMap = new Map<number, number>();
  let maxDeptBottom = deptRowY;

  for (const L of layouts) {
    const { dept, deptPos, w, h } = L;
    const rows = positionsByGradeRows(deptPos);

    maxDeptBottom = Math.max(maxDeptBottom, deptRowY + h);

    nodes.push({
      id: `dept-${dept.id}`,
      type: "deptGroup",
      position: { x: deptLeft, y: deptRowY },
      style: { width: w, height: h, overflow: "visible" },
      data: { label: dept.name, colour: deptColourMap.get(dept.id) ?? DEPT_COLOURS[0] },
      selectable: false,
      draggable: false,
      zIndex: NODE_Z_DEPT,
    });

    let py = GROUP_PADDING + 12;
    for (const row of rows) {
      const g = gradeOf(row[0]!);
      const absY = deptRowY + py;
      gradeYMap.set(g, Math.max(gradeYMap.get(g) ?? 0, absY));
      const xs = rowLeftOriginsInContainer(row.length, NODE_W, GAP_X_DEPT, w);
      row.forEach((pos, i) => {
        nodes.push({
          id: `pos-${pos.id}`,
          type: "position",
          parentId: `dept-${dept.id}`,
          extent: "parent",
          position: { x: xs[i] ?? 0, y: py },
          data: {
            label: pos.title,
            description: pos.description,
            gradeLevel: gradeOf(pos),
          },
          draggable: true,
          zIndex: NODE_Z_POSITION,
        } as Node);
      });
      py += NODE_H + GROUP_GAP + 8;
    }

    deptLeft += w + deptGap;
  }

  const rightMostDeptRight = layouts.length > 0 ? deptLeft - deptGap : 0;
  const GAP_NO_DEPT_SIDE = 44;

  const noDeptByGrade = new Map<number, OrgPosition[]>();
  for (const p of noDeptList) {
    const g = gradeOf(p);
    const list = noDeptByGrade.get(g) ?? [];
    list.push(p);
    noDeptByGrade.set(g, list);
  }
  const noDeptGradesSorted = [...noDeptByGrade.keys()].sort((a, b) => a - b);
  let orphanRowY = maxDeptBottom + 48;

  for (const g of noDeptGradesSorted) {
    const plist = noDeptByGrade.get(g)!;
    plist.sort((a, b) => a.title.localeCompare(b.title));
    const hasDeptRowForGrade = gradeYMap.has(g);
    const y = hasDeptRowForGrade ? (gradeYMap.get(g) ?? orphanRowY) : orphanRowY;
    const rowW = plist.length * NODE_W + Math.max(0, plist.length - 1) * GAP_X_SUITE;
    const startX =
      layouts.length > 0 && hasDeptRowForGrade
        ? rightMostDeptRight + GAP_NO_DEPT_SIDE
        : -rowW / 2;
    plist.forEach((pos, i) => {
      nodes.push({
        id: `pos-${pos.id}`,
        type: "position",
        position: { x: startX + i * (NODE_W + GAP_X_SUITE), y },
        data: {
          label: pos.title,
          description: pos.description,
          gradeLevel: gradeOf(pos),
        },
        draggable: true,
        zIndex: NODE_Z_POSITION,
      });
    });
    if (!hasDeptRowForGrade) {
      orphanRowY += NODE_H + GROUP_GAP + 8;
    }
  }

  const reportMarker = { ...EDGE_MARKER, color: "#4F46E5" };

  const subsByManager = new Map<string, OrgPosition[]>();
  for (const pos of positions) {
    if (!pos.reports_to_id) continue;
    const list = subsByManager.get(pos.reports_to_id) ?? [];
    list.push(pos);
    subsByManager.set(pos.reports_to_id, list);
  }
  const offsetByEdgeId = new Map<string, number>();
  subsByManager.forEach((subs, _mgrId) => {
    const sorted = [...subs].sort(
      (a, b) =>
        nodeCenterInGraph(nodes, `pos-${a.id}`).x - nodeCenterInGraph(nodes, `pos-${b.id}`).x,
    );
    const n = sorted.length;
    sorted.forEach((p, i) => {
      const slot = n <= 1 ? 0 : i - (n - 1) / 2;
      offsetByEdgeId.set(`reports-${p.reports_to_id}-${p.id}`, slot * REPORT_EDGE_OFFSET_STEP);
    });
  });

  /* Reporting: subordinate (source) exits top → travels up → manager (target) receives at bottom.
     This keeps lines clean in a top-down hierarchy and avoids arrows at the top of senior nodes. */
  for (const pos of positions) {
    if (pos.reports_to_id) {
      const offset = offsetByEdgeId.get(`reports-${pos.reports_to_id}-${pos.id}`) ?? 0;
      edges.push({
        id: `reports-${pos.reports_to_id}-${pos.id}`,
        source: `pos-${pos.id}`,
        target: `pos-${pos.reports_to_id}`,
        sourceHandle: "ts",
        targetHandle: "bt",
        type: "smoothstep",
        pathOptions: { borderRadius: 14, offset },
        zIndex: EDGE_Z_REPORT,
        animated: false,
        style: { stroke: "#4F46E5", strokeWidth: 2.25 },
        markerEnd: reportMarker,
      });
    }
  }

  if (showCollabEdges) {
    for (const collab of collaborations) {
      edges.push({
        id: `collab-${collab.id}`,
        source: `pos-${collab.from_position_id}`,
        target: `pos-${collab.to_position_id}`,
        sourceHandle: "r",
        targetHandle: "l",
        type: "smoothstep",
        zIndex: EDGE_Z_COLLAB,
        animated: true,
        style: { stroke: "#059669", strokeWidth: 2, strokeDasharray: "8 5" },
        label: "works with",
        labelStyle: { fontSize: 10, fill: "#047857", fontWeight: 600 },
        labelBgStyle: { fill: "#ECFDF5", fillOpacity: 0.95 },
      });
    }
  }

  return { nodes, edges };
}

// ─── Confirm dialog ───────────────────────────────────────────────────────────

function ConfirmDialog({
  open,
  message,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  message: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center bg-black/40 px-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-5 border border-gray-100">
        <h3 className="text-sm font-semibold text-gray-900">Are you sure?</h3>
        <p className="text-sm text-gray-600 mt-2">{message}</p>
        <div className="flex justify-end gap-2 mt-5">
          <button
            type="button"
            className="px-3 py-2 text-sm rounded-lg border border-gray-200 text-gray-700 hover:bg-gray-50"
            onClick={onCancel}
          >
            Cancel
          </button>
          <button
            type="button"
            className="px-3 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700"
            onClick={onConfirm}
          >
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── Collapsible panel section (left rail) ───────────────────────────────────

function CollapsibleSection({
  title,
  icon,
  defaultOpen = true,
  children,
}: {
  title: string;
  icon: React.ReactNode;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="border border-gray-100 rounded-xl bg-white shadow-sm overflow-hidden">
      <button
        type="button"
        className="w-full flex items-center gap-2 px-3 py-2.5 bg-slate-50 hover:bg-slate-100/90 text-left transition-colors"
        onClick={() => setOpen((v) => !v)}
      >
        <span className="text-slate-500 shrink-0">{open ? <ChevronDown size={18} /> : <ChevronRight size={18} />}</span>
        <span className="text-indigo-500 shrink-0">{icon}</span>
        <span className="text-xs font-semibold text-gray-800 uppercase tracking-wide truncate">{title}</span>
        <span className="ml-auto text-[10px] text-gray-400 font-medium">{open ? "Hide" : "Show"}</span>
      </button>
      {open ? <div className="px-3 pb-3 pt-1 border-t border-gray-100">{children}</div> : null}
    </section>
  );
}

function FitViewOnGraphChange({ signature }: { signature: string }) {
  const { fitView } = useReactFlow();
  useEffect(() => {
    const id = requestAnimationFrame(() => {
      void fitView({
        padding: 0.08,
        duration: 200,
        maxZoom: 0.95,
        minZoom: 0.08,
      });
    });
    return () => cancelAnimationFrame(id);
  }, [signature, fitView]);
  return null;
}

// ─── Export controls (must be inside ReactFlowProvider / ReactFlow tree) ──────

function ChartExportPanel({
  orgName,
  rootRef,
  isInteractive,
  setIsInteractive,
}: {
  orgName: string;
  rootRef: React.RefObject<HTMLDivElement | null>;
  isInteractive: boolean;
  setIsInteractive: React.Dispatch<React.SetStateAction<boolean>>;
}) {
  const { fitView } = useReactFlow();
  const [busy, setBusy] = useState(false);

  const runExport = useCallback(
    async (kind: "jpg" | "pdf") => {
      if (busy) return;
      setBusy(true);
      try {
        const dataUrl = await captureOrgChartViewport(rootRef.current, fitView);
        if (!dataUrl) {
          alert("Could not find the chart to export.");
          return;
        }
        if (kind === "jpg") {
          downloadJpegDataUrl(dataUrl, `org-chart-${slugDate()}.jpg`);
        } else {
          await buildProfessionalPdf(dataUrl, orgName, "Organizational structure");
        }
      } catch (e) {
        console.error(e);
        alert(
          `Export failed: ${formatApiError(e)}. Try again after the chart finishes animating.`,
        );
      } finally {
        setBusy(false);
      }
    },
    [fitView, orgName, rootRef],
  );

  return (
    <Panel position="bottom-right" className="flex flex-col gap-2 m-2">
      <button
        type="button"
        title={isInteractive ? "Lock canvas" : "Unlock canvas"}
        onClick={() => setIsInteractive((v) => !v)}
        className="flex items-center justify-center w-9 h-9 rounded-md border border-gray-200 bg-white shadow-sm text-gray-700 hover:bg-gray-50"
      >
        {isInteractive ? <Lock size={16} /> : <Unlock size={16} />}
      </button>
      <button
        type="button"
        title="Download JPG (high quality)"
        disabled={busy}
        onClick={() => runExport("jpg")}
        className="flex items-center justify-center w-9 h-9 rounded-md border border-gray-200 bg-white shadow-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
      >
        <FileImage size={16} />
      </button>
      <button
        type="button"
        title="Download PDF (A4 landscape, branded header)"
        disabled={busy}
        onClick={() => runExport("pdf")}
        className="flex items-center justify-center w-9 h-9 rounded-md border border-gray-200 bg-white shadow-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
      >
        <FileDown size={16} />
      </button>
    </Panel>
  );
}

// ─── Chart canvas ─────────────────────────────────────────────────────────────

function OrgChartCanvas({
  departments,
  positions,
  collaborations,
  orgName,
  onEditPosition,
}: {
  departments: Department[];
  positions: OrgPosition[];
  collaborations: OrgCollaboration[];
  orgName: string;
  onEditPosition: (positionId: string) => void;
}) {
  const [isInteractive, setIsInteractive] = useState(true);
  const [showCollabEdges, setShowCollabEdges] = useState(true);
  const rootRef = useRef<HTMLDivElement>(null);
  const { nodes, edges } = useMemo(
    () => buildGraph(departments, positions, collaborations, showCollabEdges),
    [departments, positions, collaborations, showCollabEdges],
  );
  const fitSignature = useMemo(
    () =>
      `f:${showCollabEdges ? 1 : 0}:${departments.length}:${positions.map((p) => p.id).join(",")}:${collaborations.map((c) => c.id).join(",")}`,
    [showCollabEdges, departments, positions, collaborations],
  );

  return (
    <div ref={rootRef} className="h-full w-full min-h-0 max-h-full overflow-hidden bg-slate-50">
      <ReactFlow
        className="!h-full !max-h-full"
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.1, maxZoom: 0.95, minZoom: 0.08 }}
        minZoom={0.08}
        maxZoom={1.5}
        proOptions={{ hideAttribution: true }}
        nodesDraggable={isInteractive}
        nodesConnectable={false}
        elementsSelectable={isInteractive}
        panOnDrag={isInteractive}
        selectionOnDrag={false}
        elevateEdgesOnSelect={false}
        elevateNodesOnSelect={false}
        onNodeClick={(_, node) => {
          if (node.type !== "position") return;
          const raw = node.id.startsWith("pos-") ? node.id.slice(4) : node.id;
          onEditPosition(raw);
        }}
      >
        <FitViewOnGraphChange signature={fitSignature} />
        <Panel position="top-right" className="m-2 mt-3">
          <button
            type="button"
            title={showCollabEdges ? "Hide works-with lines" : "Show works-with lines"}
            onClick={() => setShowCollabEdges((v) => !v)}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-200 bg-white shadow-sm text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            {showCollabEdges ? <Link2 size={16} className="text-emerald-600" /> : <Link2Off size={16} className="text-slate-400" />}
            <span className="hidden sm:inline">{showCollabEdges ? "Works-with on" : "Works-with off"}</span>
          </button>
        </Panel>
        <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#E5E7EB" />
        <Controls />
        <MiniMap
          nodeColor={(n) => (n.type === "deptGroup" ? "#C7D2FE" : "#fff")}
          maskColor="rgba(240,242,255,0.6)"
          pannable
          zoomable
        />
        <ChartExportPanel
          orgName={orgName}
          rootRef={rootRef}
          isInteractive={isInteractive}
          setIsInteractive={setIsInteractive}
        />
      </ReactFlow>
    </div>
  );
}

function EditPositionModal({
  position,
  departments,
  positions,
  collaborations,
  onClose,
  inputCls,
  selectCls,
  btnCls,
}: {
  position: OrgPosition | null;
  departments: Department[];
  positions: OrgPosition[];
  collaborations: OrgCollaboration[];
  onClose: () => void;
  inputCls: string;
  selectCls: string;
  btnCls: string;
}) {
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [grade, setGrade] = useState(3);
  const [deptId, setDeptId] = useState("");
  const [reportsToId, setReportsToId] = useState("");
  const [desc, setDesc] = useState("");
  const [addCollabPick, setAddCollabPick] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!position) return;
    setTitle(position.title);
    setGrade(gradeOf(position));
    setDeptId(position.department_id ?? "");
    setReportsToId(position.reports_to_id ?? "");
    setDesc(position.description ?? "");
    setAddCollabPick({});
  }, [position]);

  const updateMut = useMutation({
    mutationFn: () => {
      if (!position) throw new Error("No position");
      return api.put(`/api/v1/org/positions/${position.id}`, {
        title: title.trim(),
        grade_level: grade,
        department_id: deptId || null,
        reports_to_id: reportsToId || null,
        description: desc.trim() || null,
      });
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["org", "positions"] });
      onClose();
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const delCollabMut = useMutation({
    mutationFn: (cid: string) => api.delete(`/api/v1/org/collaborations/${cid}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["org", "collaborations"] }),
    onError: (e) => alert(formatApiError(e)),
  });

  const addCollabMut = useMutation({
    mutationFn: async (pairs: { from_position_id: string; to_position_id: string }[]) => {
      await Promise.all(pairs.map((p) => api.post("/api/v1/org/collaborations", p)));
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["org", "collaborations"] });
      setAddCollabPick({});
    },
    onError: (e) => alert(formatApiError(e)),
  });

  if (!position) return null;

  const peerName = (pid: string) => positions.find((p) => p.id === pid)?.title ?? pid;
  const myCollabs = collaborations.filter(
    (c) => c.from_position_id === position.id || c.to_position_id === position.id,
  );
  const otherEnd = (c: OrgCollaboration) =>
    c.from_position_id === position.id ? c.to_position_id : c.from_position_id;
  const linkedPeerIds = new Set(myCollabs.map(otherEnd));
  const addCandidates = positions.filter((p) => p.id !== position.id && !linkedPeerIds.has(p.id));
  const selectedToAdd = Object.entries(addCollabPick)
    .filter(([, v]) => v)
    .map(([k]) => k);

  return (
    <div
      className="fixed inset-0 z-[210] flex items-center justify-center bg-black/45 p-4"
      onClick={(e) => e.target === e.currentTarget && onClose()}
      role="presentation"
    >
      <div
        className="bg-white rounded-xl shadow-xl max-w-lg w-full max-h-[min(90vh,720px)] flex flex-col border border-gray-200"
        role="dialog"
        onClick={(e) => e.stopPropagation()}
        aria-modal="true"
        aria-labelledby="edit-position-title"
      >
        <div className="shrink-0 border-b border-gray-100 px-4 py-3 flex justify-between items-center gap-3">
          <h2 id="edit-position-title" className="text-base font-semibold text-gray-900 truncate pr-2">
            Edit: {position.title}
          </h2>
          <button
            type="button"
            className="p-1.5 rounded-lg text-gray-500 hover:bg-gray-100 hover:text-gray-800 shrink-0"
            onClick={onClose}
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </div>
        <div className="overflow-y-auto flex-1 min-h-0 p-4 space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Title</label>
            <input className={inputCls} value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Grade level</label>
            <select className={selectCls} value={String(grade)} onChange={(e) => setGrade(Number(e.target.value))}>
              <option value="1">1 — highest (e.g. CEO)</option>
              <option value="2">2</option>
              <option value="3">3</option>
              <option value="4">4</option>
              <option value="5">5 — most junior</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Department</label>
            <select className={selectCls} value={deptId} onChange={(e) => setDeptId(e.target.value)}>
              <option value="">C-Suite (no department)</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Reports to</label>
            <select className={selectCls} value={reportsToId} onChange={(e) => setReportsToId(e.target.value)}>
              <option value="">None</option>
              {positions
                .filter((p) => p.id !== position.id)
                .map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Description</label>
            <input className={inputCls} value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Optional" />
          </div>

          <div className="pt-2 border-t border-gray-100">
            <h3 className="text-xs font-semibold text-gray-700 uppercase tracking-wide mb-2">Works with</h3>
            {myCollabs.length === 0 ? (
              <p className="text-xs text-gray-500">No collaboration links yet.</p>
            ) : (
              <ul className="space-y-1.5 mb-3">
                {myCollabs.map((c) => (
                  <li
                    key={c.id}
                    className="flex items-center justify-between text-xs bg-emerald-50 border border-emerald-100 rounded-lg px-3 py-2"
                  >
                    <span className="text-emerald-900">{peerName(otherEnd(c))}</span>
                    <button
                      type="button"
                      className="text-red-500 hover:text-red-700 font-medium"
                      onClick={() => delCollabMut.mutate(c.id)}
                      disabled={delCollabMut.isPending}
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {addCandidates.length > 0 && (
              <div className="space-y-2">
                <p className="text-[11px] text-gray-500">Add links (this position → peer):</p>
                <div className="max-h-28 overflow-y-auto border border-gray-100 rounded-lg p-2 space-y-1.5">
                  {addCandidates.map((p) => (
                    <label key={p.id} className="flex items-center gap-2 text-xs cursor-pointer">
                      <input
                        type="checkbox"
                        checked={Boolean(addCollabPick[p.id])}
                        onChange={() =>
                          setAddCollabPick((prev) => ({
                            ...prev,
                            [p.id]: !prev[p.id],
                          }))
                        }
                        className="rounded border-gray-300"
                      />
                      {p.title}
                    </label>
                  ))}
                </div>
                <button
                  type="button"
                  className={`${btnCls} w-full justify-center opacity-90`}
                  disabled={selectedToAdd.length === 0 || addCollabMut.isPending}
                  onClick={() =>
                    addCollabMut.mutate(
                      selectedToAdd.map((toId) => ({
                        from_position_id: position.id,
                        to_position_id: toId,
                      })),
                    )
                  }
                >
                  Add selected links
                </button>
              </div>
            )}
          </div>
        </div>
        <div className="shrink-0 border-t border-gray-100 px-4 py-3 flex justify-end gap-2 bg-gray-50/80">
          <button
            type="button"
            className="px-3 py-2 text-sm rounded-lg border border-gray-200 text-gray-700 hover:bg-white"
            onClick={onClose}
          >
            Cancel
          </button>
          <button
            type="button"
            className={btnCls}
            disabled={!title.trim() || updateMut.isPending}
            onClick={() => updateMut.mutate()}
          >
            Save changes
          </button>
        </div>
      </div>
    </div>
  );
}

export default function OrgSetup() {
  const qc = useQueryClient();
  const tenants = useTenantStore((s) => s.tenants);
  const activeTenantId = useTenantStore((s) => s.activeTenantId);
  const orgName = tenants.find((t) => t.tenant_id === activeTenantId)?.name ?? "—";
  const tenantReady = Boolean(activeTenantId);

  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmMessage, setConfirmMessage] = useState("");
  const confirmActionRef = useRef<(() => void) | null>(null);

  const openConfirm = useCallback((message: string, action: () => void) => {
    setConfirmMessage(message);
    confirmActionRef.current = action;
    setConfirmOpen(true);
  }, []);

  const handleConfirmCancel = useCallback(() => {
    confirmActionRef.current = null;
    setConfirmOpen(false);
  }, []);

  const handleConfirmOk = useCallback(() => {
    confirmActionRef.current?.();
    confirmActionRef.current = null;
    setConfirmOpen(false);
  }, []);

  const depts = useQuery({
    queryKey: ["org", "departments", activeTenantId],
    enabled: tenantReady,
    queryFn: async () =>
      (await api.get<{ departments: Department[] }>("/api/v1/org/departments")).data.departments,
  });

  const positionsQ = useQuery({
    queryKey: ["org", "positions", activeTenantId],
    enabled: tenantReady,
    queryFn: async () =>
      (await api.get<{ positions: OrgPosition[] }>("/api/v1/org/positions")).data.positions,
  });

  const collabsQ = useQuery({
    queryKey: ["org", "collaborations", activeTenantId],
    enabled: tenantReady,
    queryFn: async () =>
      (await api.get<{ collaborations: OrgCollaboration[] }>("/api/v1/org/collaborations")).data
        .collaborations,
  });

  const departments = depts.data ?? [];
  const positions = positionsQ.data ?? [];
  const collaborations = collabsQ.data ?? [];

  const [deptName, setDeptName] = useState("");
  const [posTitle, setPosTitle] = useState("");
  const [posGrade, setPosGrade] = useState(3);
  const [posDept, setPosDept] = useState<string>("");
  const [posReportsTo, setPosReportsTo] = useState<string>("");
  const [posDesc, setPosDesc] = useState("");
  const [collabFrom, setCollabFrom] = useState<string>("");
  const [collabTargets, setCollabTargets] = useState<Record<string, boolean>>({});
  const [editPositionId, setEditPositionId] = useState<string | null>(null);

  useEffect(() => {
    if (editPositionId && !positions.some((p) => p.id === editPositionId)) {
      setEditPositionId(null);
    }
  }, [editPositionId, positions]);

  const addDept = useMutation({
    mutationFn: (name: string) => api.post("/api/v1/org/departments", { name, level: 0 }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["org", "departments"] });
      setDeptName("");
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const addPosition = useMutation({
    mutationFn: (payload: PositionCreatePayload) => api.post("/api/v1/org/positions", payload),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["org", "positions"] });
      await qc.refetchQueries({ queryKey: ["org", "positions", activeTenantId] });
      setPosTitle("");
      setPosGrade(3);
      setPosDept("");
      setPosReportsTo("");
      setPosDesc("");
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const addCollabBatch = useMutation({
    mutationFn: async (pairs: { from: string; to: string }[]) => {
      await Promise.all(
        pairs.map((p) =>
          api.post("/api/v1/org/collaborations", {
            from_position_id: p.from,
            to_position_id: p.to,
          }),
        ),
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["org", "collaborations"] });
      setCollabTargets({});
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const deletePosition = useMutation({
    mutationFn: (id: string) => api.delete(`/api/v1/org/positions/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["org", "positions"] });
      qc.invalidateQueries({ queryKey: ["org", "collaborations"] });
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const deleteCollab = useMutation({
    mutationFn: (id: string) => api.delete(`/api/v1/org/collaborations/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["org", "collaborations"] }),
    onError: (e) => alert(formatApiError(e)),
  });

  const deleteDept = useMutation({
    mutationFn: async (id: string) => {
      const inDept = positions.filter((p) => p.department_id === id);
      await Promise.all(inDept.map((p) => api.delete(`/api/v1/org/positions/${p.id}`)));
      return api.delete(`/api/v1/org/departments/${id}`);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["org", "departments"] });
      qc.invalidateQueries({ queryKey: ["org", "positions"] });
    },
    onError: (e) => alert(formatApiError(e)),
  });

  const inputCls =
    "w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 bg-white";
  const selectCls =
    "w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 bg-white text-gray-700";
  const btnCls =
    "flex items-center gap-1.5 px-3 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-40 transition-colors";

  const positionName = useCallback(
    (id: string) => positions.find((p) => p.id === id)?.title ?? id,
    [positions],
  );

  const toggleCollabTarget = (id: string) => {
    setCollabTargets((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const selectedCollabIds = Object.entries(collabTargets)
    .filter(([, v]) => v)
    .map(([k]) => k);

  const hasChart = departments.length > 0 || positions.length > 0;

  return (
    <div className="flex flex-col flex-1 min-h-0 h-full overflow-hidden overscroll-none bg-gray-50">
      <ConfirmDialog
        open={confirmOpen}
        message={confirmMessage}
        onConfirm={handleConfirmOk}
        onCancel={handleConfirmCancel}
      />

      {editPositionId ? (
        <EditPositionModal
          position={positions.find((p) => p.id === editPositionId) ?? null}
          departments={departments}
          positions={positions}
          collaborations={collaborations}
          onClose={() => setEditPositionId(null)}
          inputCls={inputCls}
          selectCls={selectCls}
          btnCls={btnCls}
        />
      ) : null}

      <div className="px-6 py-4 bg-white border-b border-gray-200 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Organizational Structure</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Build your org chart by adding departments, positions, and reporting lines.
          </p>
        </div>
        <div className="flex gap-3 text-xs text-gray-500">
          <span className="flex items-center gap-1.5">
            <span className="inline-block w-5 h-0.5 bg-indigo-500" />
            Reports to
          </span>
          <span className="flex items-center gap-1.5">
            <span
              className="inline-block w-5 h-0.5 bg-emerald-500"
              style={{ borderTop: "2px dashed #10B981", background: "none" }}
            />
            Works with
          </span>
        </div>
      </div>

      <div className="flex flex-1 min-h-0 overflow-hidden">
        <div className="w-[calc(0.5in+min(30rem,40vw))] max-w-[calc(0.5in+28rem)] shrink-0 min-h-0 flex min-w-0 flex-col overflow-x-hidden overflow-y-scroll overscroll-contain gap-3 p-3 bg-slate-100/50 border-r border-gray-200">
          <CollapsibleSection title="Organization name" icon={<Building2 size={16} />} defaultOpen>
            <div className="rounded-lg border border-indigo-100 bg-gradient-to-br from-indigo-50 to-white px-3 py-2.5">
              <p className="text-lg font-bold text-gray-900 truncate" title={orgName}>
                {orgName}
              </p>
            </div>
          </CollapsibleSection>

          <CollapsibleSection title="Departments" icon={<Building2 size={16} />} defaultOpen>
            <ul className="space-y-1.5 mb-3">
              {departments.map((d, i) => {
                const col = deptColour(i);
                return (
                  <li
                    key={d.id}
                    className="flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium"
                    style={{ background: col.bg, border: `1px solid ${col.border}`, color: col.header }}
                  >
                    <span>{d.name}</span>
                    <button
                      type="button"
                      onClick={() =>
                        openConfirm(`Delete department "${d.name}" and its org positions in this department?`, () =>
                          deleteDept.mutate(d.id),
                        )
                      }
                      className="text-gray-400 hover:text-red-500 ml-2"
                      title="Remove department"
                    >
                      <Trash2 size={13} />
                    </button>
                  </li>
                );
              })}
              {departments.length === 0 && (
                <li className="text-xs text-gray-400 italic">No departments yet.</li>
              )}
            </ul>
            <div className="flex gap-2">
              <input
                className={inputCls}
                value={deptName}
                onChange={(e) => setDeptName(e.target.value)}
                placeholder="Department name…"
                onKeyDown={(e) => {
                  if (e.key === "Enter" && deptName.trim()) {
                    const n = deptName.trim();
                    openConfirm(`Add department "${n}"?`, () => addDept.mutate(n));
                  }
                }}
              />
              <button
                type="button"
                className={btnCls}
                disabled={!deptName}
                onClick={() => {
                  const n = deptName.trim();
                  openConfirm(`Add department "${n}"?`, () => addDept.mutate(n));
                }}
              >
                <Plus size={14} />
              </button>
            </div>
          </CollapsibleSection>

          <CollapsibleSection title="Positions" icon={<Users size={16} />} defaultOpen>
            <div className="space-y-2">
              <input
                className={inputCls}
                value={posTitle}
                onChange={(e) => setPosTitle(e.target.value)}
                placeholder="Position title…"
              />
              <select
                className={selectCls}
                value={String(posGrade)}
                onChange={(e) => setPosGrade(Number(e.target.value))}
              >
                <option value="1">Grade level 1 (highest — e.g. CEO)</option>
                <option value="2">Grade level 2</option>
                <option value="3">Grade level 3</option>
                <option value="4">Grade level 4</option>
                <option value="5">Grade level 5 (most junior)</option>
              </select>
              <select className={selectCls} value={posDept} onChange={(e) => setPosDept(e.target.value)}>
                <option value="">— C-Suite (no department) —</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
              <select className={selectCls} value={posReportsTo} onChange={(e) => setPosReportsTo(e.target.value)}>
                <option value="">— Reports to (none) —</option>
                {positions.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
              <input
                className={inputCls}
                value={posDesc}
                onChange={(e) => setPosDesc(e.target.value)}
                placeholder="Description (optional)…"
              />
              <button
                type="button"
                className={`${btnCls} w-full justify-center`}
                disabled={!posTitle.trim()}
                onClick={() => {
                  const payload: PositionCreatePayload = {
                    title: posTitle.trim(),
                    grade_level: posGrade,
                    department_id: posDept || null,
                    reports_to_id: posReportsTo || null,
                    description: posDesc.trim() || null,
                  };
                  openConfirm(
                    `Add position "${payload.title}" (grade ${payload.grade_level})${payload.department_id ? "" : " as C-Suite"}?`,
                    () => addPosition.mutate(payload),
                  );
                }}
              >
                <Plus size={14} /> Save position
              </button>
            </div>

            {positions.length > 0 && (
              <ul className="mt-3 space-y-1.5">
                {positions.map((p) => (
                  <li
                    key={p.id}
                    className="flex items-center justify-between bg-gray-50 border border-gray-100 rounded-lg px-3 py-2 text-xs text-gray-700"
                  >
                    <div>
                      <span className="font-medium">
                        {p.title} <span className="text-indigo-600">G{gradeOf(p)}</span>
                      </span>
                      {p.department_id ? (
                        <span className="text-gray-400 ml-1">
                          · {departments.find((d) => d.id === p.department_id)?.name}
                        </span>
                      ) : (
                        <span className="text-gray-400 ml-1">· C-Suite</span>
                      )}
                      {p.reports_to_id && (
                        <div className="text-gray-400">↳ {positionName(p.reports_to_id)}</div>
                      )}
                    </div>
                    <div className="flex items-center gap-0.5 shrink-0">
                      <button
                        type="button"
                        onClick={() => setEditPositionId(p.id)}
                        className="p-1.5 text-gray-400 hover:text-indigo-600 rounded-md hover:bg-white"
                        title="Edit position & relations"
                      >
                        <Pencil size={13} />
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          openConfirm(`Delete position "${p.title}"?`, () => deletePosition.mutate(p.id))
                        }
                        className="p-1.5 text-gray-400 hover:text-red-500 rounded-md hover:bg-white"
                        title="Remove position"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CollapsibleSection>

          <CollapsibleSection title="Works with" icon={<Link2 size={16} />} defaultOpen={false}>
            {positions.length < 2 ? (
              <p className="text-xs text-gray-400 italic">Add at least 2 positions to create links.</p>
            ) : (
              <div className="space-y-2">
                <select className={selectCls} value={collabFrom} onChange={(e) => setCollabFrom(e.target.value)}>
                  <option value="">— From position —</option>
                  {positions.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}
                </select>
                <p className="text-[11px] text-gray-500">Select any number of positions (or none):</p>
                <div className="max-h-36 overflow-y-auto border border-gray-100 rounded-lg p-2 space-y-1.5 bg-gray-50/50">
                  {positions
                    .filter((p) => p.id !== collabFrom)
                    .map((p) => (
                      <label key={p.id} className="flex items-center gap-2 text-xs cursor-pointer">
                        <input
                          type="checkbox"
                          checked={Boolean(collabTargets[p.id])}
                          onChange={() => toggleCollabTarget(p.id)}
                          className="rounded border-gray-300"
                        />
                        <span>{p.title}</span>
                      </label>
                    ))}
                </div>
                <button
                  type="button"
                  className={`${btnCls} w-full justify-center`}
                  disabled={!collabFrom || selectedCollabIds.length === 0}
                  title={!collabFrom ? "Pick a source position" : selectedCollabIds.length === 0 ? "Select at least one peer" : undefined}
                  onClick={() => {
                    const pairs = selectedCollabIds.map((toId) => ({ from: collabFrom, to: toId }));
                    openConfirm(
                      `Create ${pairs.length} collaboration link(s) from "${positionName(collabFrom)}"?`,
                      () => addCollabBatch.mutate(pairs),
                    );
                  }}
                >
                  <Link2 size={14} /> Save collaborations
                </button>
              </div>
            )}

            {collaborations.length > 0 && (
              <ul className="mt-3 space-y-1.5">
                {collaborations.map((c) => (
                  <li
                    key={c.id}
                    className="flex items-center justify-between bg-emerald-50 border border-emerald-100 rounded-lg px-3 py-2 text-xs text-emerald-800"
                  >
                    <span>
                      {positionName(c.from_position_id)}
                      <span className="text-emerald-400 mx-1">↔</span>
                      {positionName(c.to_position_id)}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        openConfirm("Remove this collaboration link?", () => deleteCollab.mutate(c.id))
                      }
                      className="text-emerald-400 hover:text-red-500 ml-2 shrink-0"
                    >
                      <Trash2 size={13} />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </CollapsibleSection>
        </div>

        <div className="flex-1 relative min-h-0 min-w-0 flex flex-col overflow-hidden isolate">
          {!hasChart ? (
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center text-gray-400 gap-3 pointer-events-none overflow-hidden">
              <Building2 size={48} className="opacity-20" />
              <div>
                <p className="font-medium text-gray-500">Your org chart will appear here.</p>
                <p className="text-sm mt-1">Add a department or a position on the left.</p>
              </div>
            </div>
          ) : (
            <ReactFlowProvider>
              <div className="flex-1 min-h-0 w-full">
                <OrgChartCanvas
                  departments={departments}
                  positions={positions}
                  collaborations={collaborations}
                  orgName={orgName}
                  onEditPosition={setEditPositionId}
                />
              </div>
            </ReactFlowProvider>
          )}
        </div>
      </div>
    </div>
  );
}
