import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  MousePointer2, Minus, DoorOpen, Square, Trash2, Hand,
  Undo2, Redo2, Save, ChevronLeft, Circle,
} from "lucide-react";
import { useProjectStore } from "@/store/projectStore";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

const Sep = () => <div className="w-px h-6 bg-zinc-800 mx-1" />;

const ToolBtn = ({ icon: Icon, label, active, onClick, testId, disabled }) => (
  <Tooltip>
    <TooltipTrigger asChild>
      <button
        onClick={onClick}
        className={`tool-btn ${active ? "active" : ""}`}
        data-testid={testId}
        disabled={disabled}
        aria-label={label}
      >
        <Icon size={18} strokeWidth={1.75} />
      </button>
    </TooltipTrigger>
    <TooltipContent side="bottom" className="bg-zinc-900 border-zinc-800 text-zinc-100 font-mono text-xs">
      {label}
    </TooltipContent>
  </Tooltip>
);

export default function TopToolbar() {
  const navigate = useNavigate();
  const activeTool = useProjectStore((s) => s.activeTool);
  const setActiveTool = useProjectStore((s) => s.setActiveTool);
  const activeModule = useProjectStore((s) => s.activeModule);
  const undo = useProjectStore((s) => s.undo);
  const redo = useProjectStore((s) => s.redo);
  const past = useProjectStore((s) => s.past);
  const future = useProjectStore((s) => s.future);
  const saveProject = useProjectStore((s) => s.saveProject);
  const saving = useProjectStore((s) => s.saving);
  const lastSavedAt = useProjectStore((s) => s.lastSavedAt);
  const projectName = useProjectStore((s) => s.projectName);
  const renameProject = useProjectStore((s) => s.renameProject);

  const handleSave = async () => {
    try {
      await saveProject();
      toast.success("Projeto salvo");
    } catch (e) {
      toast.error("Erro ao salvar", { description: String(e.message || e) });
    }
  };

  const handleUndo = () => {
    if (!undo()) toast.info("Nada para desfazer");
  };
  const handleRedo = () => {
    if (!redo()) toast.info("Nada para refazer");
  };

  // Keyboard shortcuts
  useEffect(() => {
    const onKey = (e) => {
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key === "z" && !e.shiftKey) { e.preventDefault(); handleUndo(); }
      else if (mod && (e.key === "y" || (e.key === "z" && e.shiftKey))) { e.preventDefault(); handleRedo(); }
      else if (mod && e.key === "s") { e.preventDefault(); handleSave(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const isVesta = activeModule === "vesta";
  const isPlaceable = activeModule === "lares" || activeModule === "naiade";

  return (
    <TooltipProvider delayDuration={200}>
      <div className="h-14 flex items-center gap-2 px-3 bg-zinc-950 border-b border-zinc-800 no-select" data-testid="top-toolbar">
        <Button
          variant="ghost"
          size="sm"
          className="text-zinc-400 hover:text-zinc-100 h-8 px-2"
          onClick={() => navigate("/")}
          data-testid="back-to-projects-btn"
        >
          <ChevronLeft size={16} className="mr-1" />
          <span className="font-heading text-sm">Projetos</span>
        </Button>

        <Sep />

        <input
          value={projectName}
          onChange={(e) => renameProject(e.target.value)}
          className="bg-transparent text-zinc-100 font-heading text-sm px-2 py-1 rounded border border-transparent hover:border-zinc-800 focus:border-blue-500 focus:outline-none w-64"
          data-testid="project-name-input"
        />

        <Sep />

        {/* Vesta tools */}
        <ToolBtn icon={MousePointer2} label="Selecionar (V)" active={activeTool === "select"} onClick={() => setActiveTool("select")} testId="tool-select" />
        <ToolBtn icon={Hand} label="Panorâmica (Espaço)" active={activeTool === "pan"} onClick={() => setActiveTool("pan")} testId="tool-pan" />

        <Sep />

        <ToolBtn icon={Minus} label="Parede (W)" active={activeTool === "wall"} onClick={() => setActiveTool("wall")} testId="tool-wall" disabled={!isVesta} />
        <ToolBtn icon={DoorOpen} label="Porta (D)" active={activeTool === "door"} onClick={() => setActiveTool("door")} testId="tool-door" disabled={!isVesta} />
        <ToolBtn icon={Square} label="Janela (J)" active={activeTool === "window"} onClick={() => setActiveTool("window")} testId="tool-window" disabled={!isVesta} />

        <Sep />

        {isPlaceable && (
          <>
            <ToolBtn icon={Circle} label="Colocar (via catálogo)" active={activeTool === "place"} onClick={() => setActiveTool("place")} testId="tool-place" />
            <Sep />
          </>
        )}

        <ToolBtn icon={Trash2} label="Excluir (Del)" active={activeTool === "delete"} onClick={() => setActiveTool("delete")} testId="tool-delete" />

        <Sep />

        <ToolBtn icon={Undo2} label="Desfazer (Ctrl+Z)" onClick={handleUndo} testId="undo-btn" disabled={past.length === 0} />
        <ToolBtn icon={Redo2} label="Refazer (Ctrl+Y)" onClick={handleRedo} testId="redo-btn" disabled={future.length === 0} />

        <div className="flex-1" />

        <div className="font-mono text-[11px] text-zinc-500" data-testid="save-status">
          {saving ? "SALVANDO…" : lastSavedAt ? `SALVO ${new Date(lastSavedAt).toLocaleTimeString("pt-BR")}` : "NÃO SALVO"}
        </div>

        <Button
          onClick={handleSave}
          size="sm"
          className="bg-blue-600 hover:bg-blue-500 text-white h-8"
          data-testid="save-btn"
          disabled={saving}
        >
          <Save size={14} className="mr-1.5" />
          Salvar
        </Button>
      </div>
    </TooltipProvider>
  );
}
