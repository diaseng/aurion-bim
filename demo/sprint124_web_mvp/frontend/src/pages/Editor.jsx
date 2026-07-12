import { useEffect, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useProjectStore } from "@/store/projectStore";
import TopToolbar from "@/components/TopToolbar";
import LeftSidebar from "@/components/LeftSidebar";
import RightSidebar from "@/components/RightSidebar";
import Canvas2D from "@/components/Canvas2D";

export default function Editor() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const loadProject = useProjectStore((s) => s.loadProject);
  const saveProject = useProjectStore((s) => s.saveProject);
  const data = useProjectStore((s) => s.data);
  const currentId = useProjectStore((s) => s.projectId);
  const reset = useProjectStore((s) => s.reset);
  const dirtyRef = useRef(false);
  const autosaveRef = useRef(null);

  // Load
  useEffect(() => {
    (async () => {
      try {
        await loadProject(projectId);
      } catch {
        toast.error("Projeto não encontrado");
        navigate("/");
      }
    })();
    return () => reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  // Auto-save: 5s of inactivity triggers save
  useEffect(() => {
    if (!currentId) return;
    dirtyRef.current = true;
    if (autosaveRef.current) clearTimeout(autosaveRef.current);
    autosaveRef.current = setTimeout(async () => {
      if (!dirtyRef.current) return;
      try {
        await saveProject();
        dirtyRef.current = false;
        toast.success("Auto-Save", { duration: 1500 });
      } catch { /* silent-ish; toolbar shows status */ }
    }, 5000);
    return () => autosaveRef.current && clearTimeout(autosaveRef.current);
  }, [data, currentId, saveProject]);

  if (!currentId) {
    return (
      <div className="h-screen w-screen flex items-center justify-center bg-zinc-950 text-zinc-500 font-mono text-sm">
        Carregando projeto…
      </div>
    );
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-zinc-950" data-testid="editor-page">
      <TopToolbar />
      <div className="flex flex-1 overflow-hidden">
        <LeftSidebar />
        <Canvas2D />
        <RightSidebar />
      </div>
    </div>
  );
}
