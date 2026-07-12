/**
 * Canvas2D — 2D BIM drafting canvas (Vesta / Lares / Naiade).
 * Pan (space+drag or middle-click), zoom (wheel), grid, snap.
 */
import { useEffect, useRef, useState, useCallback } from "react";
import { useProjectStore } from "@/store/projectStore";
import { snapPoint, projectOnSegment, wallPointAtT, wallAngle, dist } from "@/utils/geometry";

const GRID = 50; // cm
const SUB_GRID_EVERY = 5; // major line every 5 cells

export default function Canvas2D() {
  const canvasRef = useRef(null);
  const wrapperRef = useRef(null);
  const [view, setView] = useState({ x: 0, y: 0, zoom: 1 });
  const [cursor, setCursor] = useState({ x: 0, y: 0 });
  const [drawStart, setDrawStart] = useState(null);
  const [isPanning, setIsPanning] = useState(false);
  const panStart = useRef(null);
  const [dragging, setDragging] = useState(null);

  const data = useProjectStore((s) => s.data);
  const activeTool = useProjectStore((s) => s.activeTool);
  const activeModule = useProjectStore((s) => s.activeModule);
  const activeFamily = useProjectStore((s) => s.activeFamily);
  const selectedId = useProjectStore((s) => s.selectedId);
  const setSelectedId = useProjectStore((s) => s.setSelectedId);
  const addWall = useProjectStore((s) => s.addWall);
  const addOpening = useProjectStore((s) => s.addOpening);
  const placeItem = useProjectStore((s) => s.placeItem);
  const deleteElement = useProjectStore((s) => s.deleteElement);
  const moveInstance = useProjectStore((s) => s.moveInstance);

  // world <-> screen
  const screenToWorld = useCallback((sx, sy) => ({
    x: (sx - view.x) / view.zoom,
    y: (sy - view.y) / view.zoom,
  }), [view]);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#18181b";
    ctx.fillRect(0, 0, rect.width, rect.height);

    // apply view
    ctx.save();
    ctx.translate(view.x, view.y);
    ctx.scale(view.zoom, view.zoom);

    // grid
    const step = GRID;
    const worldTL = screenToWorld(0, 0);
    const worldBR = screenToWorld(rect.width, rect.height);
    const startX = Math.floor(worldTL.x / step) * step;
    const startY = Math.floor(worldTL.y / step) * step;

    ctx.lineWidth = 1 / view.zoom;
    for (let x = startX; x <= worldBR.x; x += step) {
      ctx.strokeStyle = ((x / step) % SUB_GRID_EVERY === 0) ? "#3f3f46" : "#27272a";
      ctx.beginPath();
      ctx.moveTo(x, worldTL.y);
      ctx.lineTo(x, worldBR.y);
      ctx.stroke();
    }
    for (let y = startY; y <= worldBR.y; y += step) {
      ctx.strokeStyle = ((y / step) % SUB_GRID_EVERY === 0) ? "#3f3f46" : "#27272a";
      ctx.beginPath();
      ctx.moveTo(worldTL.x, y);
      ctx.lineTo(worldBR.x, y);
      ctx.stroke();
    }

    // origin cross
    ctx.strokeStyle = "#60a5fa";
    ctx.lineWidth = 1.5 / view.zoom;
    ctx.beginPath();
    ctx.moveTo(-15, 0); ctx.lineTo(15, 0);
    ctx.moveTo(0, -15); ctx.lineTo(0, 15);
    ctx.stroke();

    // outdoor (pools/decks/outdoor) — draw first as background
    for (const p of data.pools) drawItem(ctx, p, "#38bdf8", selectedId === p.id, view.zoom);
    for (const dk of data.decks) drawItem(ctx, dk, dk.color || "#a16207", selectedId === dk.id, view.zoom);
    for (const o of data.outdoor) drawItem(ctx, o, o.color || "#a1a1aa", selectedId === o.id, view.zoom);

    // furniture
    for (const f of data.furniture) drawItem(ctx, f, f.color || "#a1a1aa", selectedId === f.id, view.zoom);

    // walls
    for (const w of data.walls) drawWall(ctx, w, selectedId === w.id, view.zoom);

    // openings
    for (const dr of data.doors) drawOpening(ctx, dr, data.walls, "#fbbf24", "door", selectedId === dr.id, view.zoom);
    for (const wn of data.windows) drawOpening(ctx, wn, data.walls, "#60a5fa", "window", selectedId === wn.id, view.zoom);

    // preview wall
    if (activeTool === "wall" && drawStart) {
      const snapped = snapPoint(cursor, GRID / 5);
      ctx.strokeStyle = "#3b82f6";
      ctx.lineWidth = 15 / view.zoom;
      ctx.globalAlpha = 0.4;
      ctx.beginPath();
      ctx.moveTo(drawStart.x, drawStart.y);
      ctx.lineTo(snapped.x, snapped.y);
      ctx.stroke();
      ctx.globalAlpha = 1;
      // dimension label
      const d = Math.hypot(snapped.x - drawStart.x, snapped.y - drawStart.y) / 100;
      ctx.fillStyle = "#f8fafc";
      ctx.font = `${12 / view.zoom}px 'JetBrains Mono'`;
      ctx.fillText(`${d.toFixed(2)} m`, (drawStart.x + snapped.x) / 2 + 6, (drawStart.y + snapped.y) / 2 - 6);
    }

    // preview placement
    if (activeTool === "place" && activeFamily) {
      const snapped = snapPoint(cursor, GRID / 5);
      ctx.globalAlpha = 0.5;
      ctx.fillStyle = activeFamily.color || "#a1a1aa";
      ctx.fillRect(snapped.x - activeFamily.w / 2, snapped.y - activeFamily.h / 2, activeFamily.w, activeFamily.h);
      ctx.strokeStyle = "#3b82f6";
      ctx.lineWidth = 2 / view.zoom;
      ctx.strokeRect(snapped.x - activeFamily.w / 2, snapped.y - activeFamily.h / 2, activeFamily.w, activeFamily.h);
      ctx.globalAlpha = 1;
    }

    ctx.restore();
  }, [data, view, activeTool, activeFamily, cursor, drawStart, selectedId, screenToWorld]);

  useEffect(() => { draw(); }, [draw]);
  useEffect(() => {
    const onResize = () => draw();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [draw]);

  // ---------- pointer handlers ----------
  const onMouseMove = (e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    const world = screenToWorld(sx, sy);
    setCursor(world);

    if (isPanning && panStart.current) {
      const dx = e.clientX - panStart.current.px;
      const dy = e.clientY - panStart.current.py;
      setView((v) => ({ ...v, x: panStart.current.vx + dx, y: panStart.current.vy + dy }));
    }

    if (dragging) {
      const dx = world.x - dragging.lastWorld.x;
      const dy = world.y - dragging.lastWorld.y;
      moveInstance(dragging.id, dx, dy);
      setDragging({ ...dragging, lastWorld: world });
    }
  };

  const hitTest = (world) => {
    // instances first (top-down: outdoor last drawn on top)
    const all = [
      ...data.walls.map((w) => ({ el: w, kind: "wall" })),
      ...data.doors.map((o) => ({ el: o, kind: "door" })),
      ...data.windows.map((o) => ({ el: o, kind: "window" })),
      ...data.furniture.map((o) => ({ el: o, kind: "furniture" })),
      ...data.pools.map((o) => ({ el: o, kind: "pool" })),
      ...data.decks.map((o) => ({ el: o, kind: "deck" })),
      ...data.outdoor.map((o) => ({ el: o, kind: "outdoor" })),
    ];
    for (let i = all.length - 1; i >= 0; i--) {
      const { el, kind } = all[i];
      if (["furniture", "pool", "deck", "outdoor"].includes(kind)) {
        if (
          world.x >= el.x - el.w / 2 && world.x <= el.x + el.w / 2 &&
          world.y >= el.y - el.h / 2 && world.y <= el.y + el.h / 2
        ) return { el, kind };
      } else if (kind === "wall") {
        const { distance } = projectOnSegment(world, el.a, el.b);
        if (distance < 12) return { el, kind };
      } else {
        // door/window: find its wall and pt
        const w = data.walls.find((x) => x.id === el.wallId);
        if (!w) continue;
        const pt = wallPointAtT(w, el.t);
        if (dist(pt, world) < 20) return { el, kind };
      }
    }
    return null;
  };

  const onMouseDown = (e) => {
    if (e.button === 1 || (e.button === 0 && e.shiftKey) || activeTool === "pan") {
      setIsPanning(true);
      panStart.current = { px: e.clientX, py: e.clientY, vx: view.x, vy: view.y };
      return;
    }
    const rect = canvasRef.current.getBoundingClientRect();
    const world = screenToWorld(e.clientX - rect.left, e.clientY - rect.top);
    const snapped = snapPoint(world, GRID / 5);

    if (activeTool === "wall") {
      if (!drawStart) setDrawStart(snapped);
      else {
        addWall(drawStart, snapped);
        setDrawStart(null);
      }
      return;
    }
    if (activeTool === "door" || activeTool === "window") {
      // find nearest wall
      let best = null;
      for (const w of data.walls) {
        const p = projectOnSegment(world, w.a, w.b);
        if (p.distance < 25 && (!best || p.distance < best.p.distance)) best = { w, p };
      }
      if (best) addOpening(activeTool, best.w.id, best.p.t);
      return;
    }
    if (activeTool === "place" && activeFamily) {
      placeItem(activeFamily, snapped.x, snapped.y);
      return;
    }
    if (activeTool === "delete") {
      const hit = hitTest(world);
      if (hit) deleteElement(hit.el.id);
      return;
    }
    if (activeTool === "select") {
      const hit = hitTest(world);
      if (hit) {
        setSelectedId(hit.el.id);
        if (["furniture", "pool", "deck", "outdoor"].includes(hit.kind)) {
          setDragging({ id: hit.el.id, lastWorld: world });
        }
      } else {
        setSelectedId(null);
      }
    }
  };

  const onMouseUp = () => {
    setIsPanning(false);
    panStart.current = null;
    setDragging(null);
  };

  const onWheel = (e) => {
    e.preventDefault();
    const rect = canvasRef.current.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    const world = screenToWorld(sx, sy);
    const factor = e.deltaY < 0 ? 1.1 : 1 / 1.1;
    const newZoom = Math.max(0.1, Math.min(5, view.zoom * factor));
    // keep world point under cursor stationary
    const nx = sx - world.x * newZoom;
    const ny = sy - world.y * newZoom;
    setView({ x: nx, y: ny, zoom: newZoom });
  };

  const onKeyDown = useCallback((e) => {
    if (e.key === "Escape") { setDrawStart(null); setSelectedId(null); }
    if ((e.key === "Delete" || e.key === "Backspace") && selectedId) deleteElement(selectedId);
  }, [selectedId, deleteElement, setSelectedId]);

  useEffect(() => {
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onKeyDown]);

  const cursorClass =
    isPanning ? "cursor-grabbing" :
    (activeTool === "wall" || activeTool === "door" || activeTool === "window" || activeTool === "place") ? "cursor-crosshair" :
    activeTool === "pan" ? "cursor-grab" : "";

  return (
    <div ref={wrapperRef} className="relative flex-1 h-full w-full overflow-hidden bg-zinc-900" data-testid="canvas-wrapper">
      <canvas
        ref={canvasRef}
        className={`w-full h-full block ${cursorClass}`}
        onMouseMove={onMouseMove}
        onMouseDown={onMouseDown}
        onMouseUp={onMouseUp}
        onMouseLeave={onMouseUp}
        onWheel={onWheel}
        data-testid="bim-canvas"
      />
      {/* HUD */}
      <div className="absolute bottom-2 left-2 font-mono text-[11px] text-zinc-400 bg-zinc-950/80 border border-zinc-800 rounded px-2 py-1"
           data-testid="canvas-hud">
        <span data-testid="hud-coords">X:{cursor.x.toFixed(0)} Y:{cursor.y.toFixed(0)}</span>
        <span className="mx-2 text-zinc-700">|</span>
        <span data-testid="hud-zoom">ZOOM:{(view.zoom * 100).toFixed(0)}%</span>
        <span className="mx-2 text-zinc-700">|</span>
        <span data-testid="hud-tool">TOOL:{activeTool.toUpperCase()}</span>
        <span className="mx-2 text-zinc-700">|</span>
        <span data-testid="hud-module">MOD:{activeModule.toUpperCase()}</span>
      </div>
    </div>
  );
}

// ---------- drawing helpers ----------

function drawWall(ctx, w, selected, zoom) {
  ctx.strokeStyle = selected ? "#3b82f6" : "#f4f4f5";
  ctx.lineWidth = (w.thickness || 15);
  ctx.lineCap = "butt";
  ctx.beginPath();
  ctx.moveTo(w.a.x, w.a.y);
  ctx.lineTo(w.b.x, w.b.y);
  ctx.stroke();
  if (selected) {
    ctx.strokeStyle = "#60a5fa";
    ctx.lineWidth = 2 / zoom;
    ctx.beginPath();
    ctx.moveTo(w.a.x, w.a.y);
    ctx.lineTo(w.b.x, w.b.y);
    ctx.stroke();
  }
}

function drawItem(ctx, it, color, selected, zoom) {
  ctx.save();
  ctx.translate(it.x, it.y);
  ctx.rotate(((it.rotation || 0) * Math.PI) / 180);
  ctx.fillStyle = color;
  ctx.fillRect(-it.w / 2, -it.h / 2, it.w, it.h);
  ctx.strokeStyle = selected ? "#3b82f6" : "#09090b";
  ctx.lineWidth = (selected ? 2 : 1) / zoom;
  ctx.strokeRect(-it.w / 2, -it.h / 2, it.w, it.h);
  // family label
  ctx.fillStyle = "#09090b";
  ctx.font = `${11 / zoom}px 'JetBrains Mono'`;
  const label = `${it.family || ""}`;
  const tw = ctx.measureText(label).width;
  if (tw < it.w - 8 && it.h > 20) {
    ctx.fillText(label, -tw / 2, 4 / zoom);
  }
  ctx.restore();
}

function drawOpening(ctx, o, walls, color, kind, selected, zoom) {
  const w = walls.find((x) => x.id === o.wallId);
  if (!w) return;
  const pt = wallPointAtT(w, o.t);
  const ang = wallAngle(w);
  const width = o.width || (kind === "door" ? 80 : 120);
  ctx.save();
  ctx.translate(pt.x, pt.y);
  ctx.rotate(ang);
  // clear wall segment
  ctx.fillStyle = "#18181b";
  ctx.fillRect(-width / 2, -(w.thickness || 15) / 2 - 1, width, (w.thickness || 15) + 2);
  // opening marker
  ctx.strokeStyle = selected ? "#3b82f6" : color;
  ctx.lineWidth = 2 / zoom;
  ctx.strokeRect(-width / 2, -(w.thickness || 15) / 2, width, (w.thickness || 15));
  if (kind === "door") {
    // arc showing door swing
    ctx.beginPath();
    ctx.arc(-width / 2, 0, width, 0, -Math.PI / 2, true);
    ctx.stroke();
  } else {
    // window: parallel lines
    ctx.beginPath();
    ctx.moveTo(-width / 2, -3); ctx.lineTo(width / 2, -3);
    ctx.moveTo(-width / 2, 3); ctx.lineTo(width / 2, 3);
    ctx.stroke();
  }
  ctx.restore();
}
