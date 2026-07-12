/**
 * ProjectStore — Central BIM state manager.
 *
 * Preserves the technical patrimony: central BIM model with
 * walls / doors / windows / furniture / pools / decks / outdoor.
 * Family / Type / Instance model.
 * Undo/Redo history via immutable snapshots.
 */
import { create } from "zustand";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const EMPTY_DATA = {
  walls: [],
  doors: [],
  windows: [],
  furniture: [],
  pools: [],
  decks: [],
  outdoor: [],
  levels: [{ id: "level-0", name: "Térreo", elevation: 0 }],
  settings: { unit: "m", gridSize: 50, snapEnabled: true },
};

const MAX_HISTORY = 100;

export const useProjectStore = create((set, get) => ({
  // Meta
  projectId: null,
  projectName: "",
  projectDescription: "",
  // BIM data
  data: EMPTY_DATA,
  // History
  past: [],
  future: [],
  // UX
  activeModule: "vesta", // vesta | lares | naiade | saturno
  activeTool: "select",  // select | wall | door | window | delete | pan
  activeFamily: null,    // catalog item pending placement
  selectedId: null,
  saving: false,
  lastSavedAt: null,

  // ---------- setters ----------
  setActiveModule: (mod) => {
    // Reset tool when switching modules
    const map = { vesta: "select", lares: "select", naiade: "select", saturno: "select" };
    set({ activeModule: mod, activeTool: map[mod] || "select", activeFamily: null, selectedId: null });
  },
  setActiveTool: (t) => set({ activeTool: t, activeFamily: null, selectedId: null }),
  setActiveFamily: (fam) => set({ activeFamily: fam, activeTool: "place", selectedId: null }),
  setSelectedId: (id) => set({ selectedId: id }),

  // ---------- history-aware mutator ----------
  _mutate: (mutator) => {
    const state = get();
    const snapshot = JSON.parse(JSON.stringify(state.data));
    const nextData = mutator(JSON.parse(JSON.stringify(state.data)));
    const past = [...state.past, snapshot].slice(-MAX_HISTORY);
    set({ data: nextData, past, future: [] });
  },

  undo: () => {
    const { past, data, future } = get();
    if (past.length === 0) return false;
    const previous = past[past.length - 1];
    set({
      data: previous,
      past: past.slice(0, -1),
      future: [data, ...future].slice(0, MAX_HISTORY),
      selectedId: null,
    });
    return true;
  },

  redo: () => {
    const { past, data, future } = get();
    if (future.length === 0) return false;
    const next = future[0];
    set({
      data: next,
      past: [...past, data].slice(-MAX_HISTORY),
      future: future.slice(1),
      selectedId: null,
    });
    return true;
  },

  // ---------- element ops ----------
  addWall: (a, b) => {
    if (Math.hypot(a.x - b.x, a.y - b.y) < 5) return;
    get()._mutate((d) => {
      d.walls.push({
        id: `w-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        a, b,
        thickness: 15,
        height: 280,
      });
      return d;
    });
  },

  addOpening: (kind, wallId, t) => {
    // kind: "door" | "window", t: [0..1] along the wall
    get()._mutate((d) => {
      const arr = kind === "door" ? d.doors : d.windows;
      arr.push({
        id: `${kind[0]}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        wallId,
        t,
        width: kind === "door" ? 80 : 120,
      });
      return d;
    });
  },

  placeItem: (family, x, y) => {
    // family: {id, family, type, w, h, color} from catalog. Category chosen by activeModule
    const cat = get().activeModule; // "lares" or "naiade"
    get()._mutate((d) => {
      const inst = {
        id: `i-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        familyId: family.id,
        family: family.family,
        type: family.type,
        x, y,
        w: family.w,
        h: family.h,
        rotation: 0,
        color: family.color,
      };
      if (cat === "lares") {
        d.furniture.push(inst);
      } else if (cat === "naiade") {
        if (family.family === "Piscina") d.pools.push(inst);
        else if (family.family === "Deck") d.decks.push(inst);
        else d.outdoor.push(inst);
      }
      return d;
    });
  },

  moveInstance: (id, dx, dy) => {
    get()._mutate((d) => {
      for (const arr of [d.furniture, d.pools, d.decks, d.outdoor]) {
        const it = arr.find((x) => x.id === id);
        if (it) { it.x += dx; it.y += dy; return d; }
      }
      return d;
    });
  },

  deleteElement: (id) => {
    if (!id) return;
    get()._mutate((d) => {
      d.walls = d.walls.filter((w) => w.id !== id);
      d.doors = d.doors.filter((o) => o.id !== id);
      d.windows = d.windows.filter((o) => o.id !== id);
      d.furniture = d.furniture.filter((o) => o.id !== id);
      d.pools = d.pools.filter((o) => o.id !== id);
      d.decks = d.decks.filter((o) => o.id !== id);
      d.outdoor = d.outdoor.filter((o) => o.id !== id);
      return d;
    });
    set({ selectedId: null });
  },

  updateInstance: (id, patch) => {
    get()._mutate((d) => {
      for (const arr of [d.furniture, d.pools, d.decks, d.outdoor]) {
        const it = arr.find((x) => x.id === id);
        if (it) { Object.assign(it, patch); return d; }
      }
      for (const arr of [d.walls, d.doors, d.windows]) {
        const it = arr.find((x) => x.id === id);
        if (it) { Object.assign(it, patch); return d; }
      }
      return d;
    });
  },

  // ---------- persistence ----------
  loadProject: async (id) => {
    const res = await axios.get(`${API}/projects/${id}`);
    set({
      projectId: res.data.id,
      projectName: res.data.name,
      projectDescription: res.data.description || "",
      data: { ...EMPTY_DATA, ...res.data.data },
      past: [], future: [], selectedId: null,
      lastSavedAt: res.data.updated_at,
    });
  },

  saveProject: async () => {
    const { projectId, projectName, projectDescription, data } = get();
    if (!projectId) return;
    set({ saving: true });
    try {
      const res = await axios.put(`${API}/projects/${projectId}`, {
        name: projectName,
        description: projectDescription,
        data,
      });
      set({ saving: false, lastSavedAt: res.data.updated_at });
      return res.data;
    } catch (e) {
      set({ saving: false });
      throw e;
    }
  },

  renameProject: (name) => set({ projectName: name }),
  reset: () => set({ projectId: null, projectName: "", data: EMPTY_DATA, past: [], future: [], selectedId: null }),
}));

export { API };
