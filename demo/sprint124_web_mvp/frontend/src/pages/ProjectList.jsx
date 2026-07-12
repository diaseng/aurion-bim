import { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "@/components/ui/dialog";
import { Plus, FolderOpen, Trash2, Building2 } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function ProjectList() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [openNew, setOpenNew] = useState(false);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const navigate = useNavigate();

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const r = await axios.get(`${API}/projects`);
      setProjects(r.data);
    } catch (e) {
      toast.error("Erro ao carregar projetos");
    } finally { setLoading(false); }
  };

  useEffect(() => { fetchProjects(); }, []);

  const createProject = async () => {
    if (!name.trim()) {
      toast.error("Nome obrigatório");
      return;
    }
    try {
      const r = await axios.post(`${API}/projects`, { name: name.trim(), description: desc.trim() });
      toast.success("Projeto criado");
      setOpenNew(false); setName(""); setDesc("");
      navigate(`/editor/${r.data.id}`);
    } catch (e) {
      toast.error("Erro ao criar projeto");
    }
  };

  const deleteProject = async (id, e) => {
    e.stopPropagation();
    if (!window.confirm("Excluir este projeto? Esta ação não pode ser desfeita.")) return;
    try {
      await axios.delete(`${API}/projects/${id}`);
      toast.success("Projeto excluído");
      fetchProjects();
    } catch { toast.error("Erro ao excluir"); }
  };

  const loadExample = async () => {
    try {
      const r = await axios.post(`${API}/projects`, { name: "Projeto Exemplo — Casa Térrea", description: "Modelo demonstrativo Aurion BIM" });
      // Populate with example data
      const exampleData = {
        walls: [
          { id: "w1", a: {x: 0, y: 0}, b: {x: 800, y: 0}, thickness: 15, height: 280 },
          { id: "w2", a: {x: 800, y: 0}, b: {x: 800, y: 600}, thickness: 15, height: 280 },
          { id: "w3", a: {x: 800, y: 600}, b: {x: 0, y: 600}, thickness: 15, height: 280 },
          { id: "w4", a: {x: 0, y: 600}, b: {x: 0, y: 0}, thickness: 15, height: 280 },
          { id: "w5", a: {x: 400, y: 0}, b: {x: 400, y: 300}, thickness: 15, height: 280 },
          { id: "w6", a: {x: 400, y: 300}, b: {x: 800, y: 300}, thickness: 15, height: 280 },
        ],
        doors: [
          { id: "d1", wallId: "w1", t: 0.3, width: 80 },
          { id: "d2", wallId: "w5", t: 0.5, width: 80 },
        ],
        windows: [
          { id: "wn1", wallId: "w2", t: 0.3, width: 120 },
          { id: "wn2", wallId: "w4", t: 0.5, width: 120 },
        ],
        furniture: [
          { id: "f1", familyId: "sofa-3l", family: "Sofá", type: "3 Lugares", x: 200, y: 150, w: 220, h: 90, rotation: 0, color: "#71717a" },
          { id: "f2", familyId: "mesa-jantar-6", family: "Mesa de Jantar", type: "6 Lugares", x: 600, y: 150, w: 180, h: 90, rotation: 0, color: "#d4d4d8" },
          { id: "f3", familyId: "cama-casal", family: "Cama", type: "Casal", x: 200, y: 450, w: 200, h: 150, rotation: 0, color: "#e4e4e7" },
        ],
        pools: [
          { id: "p1", familyId: "piscina-retangular-m", family: "Piscina", type: "Retangular M", x: 1200, y: 300, w: 600, h: 350, rotation: 0, color: "#38bdf8" },
        ],
        decks: [
          { id: "dk1", familyId: "deck-madeira", family: "Deck", type: "Madeira", x: 1200, y: 600, w: 700, h: 200, rotation: 0, color: "#a16207" },
        ],
        outdoor: [],
        levels: [{ id: "level-0", name: "Térreo", elevation: 0 }],
        settings: { unit: "m", gridSize: 50, snapEnabled: true },
      };
      await axios.put(`${API}/projects/${r.data.id}`, { name: r.data.name, description: r.data.description, data: exampleData });
      toast.success("Projeto exemplo criado");
      navigate(`/editor/${r.data.id}`);
    } catch (e) { toast.error("Erro ao criar exemplo"); }
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 overflow-y-auto" style={{ overflow: 'auto', height: '100vh' }} data-testid="project-list-page">
      <div className="max-w-6xl mx-auto px-8 py-12">
        {/* Header */}
        <div className="flex items-end justify-between mb-12 pb-6 border-b border-zinc-800">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <div className="w-10 h-10 rounded bg-blue-600/20 border border-blue-600 flex items-center justify-center">
                <Building2 size={20} className="text-blue-400" />
              </div>
              <h1 className="font-heading text-4xl tracking-tight text-zinc-100">AURION BIM</h1>
            </div>
            <p className="font-mono text-xs text-zinc-500 ml-13 pl-13">
              SPRINT 124 · PRODUCT EVOLUTION · MODELAGEM DA INFORMAÇÃO DA CONSTRUÇÃO
            </p>
          </div>

          <div className="flex gap-2">
            <Button
              variant="outline"
              onClick={loadExample}
              className="border-zinc-800 hover:bg-zinc-900 text-zinc-200 h-9"
              data-testid="load-example-btn"
            >
              <FolderOpen size={16} className="mr-2" /> Projeto Exemplo
            </Button>

            <Dialog open={openNew} onOpenChange={setOpenNew}>
              <DialogTrigger asChild>
                <Button className="bg-blue-600 hover:bg-blue-500 text-white h-9" data-testid="new-project-btn">
                  <Plus size={16} className="mr-2" /> Novo Projeto
                </Button>
              </DialogTrigger>
              <DialogContent className="bg-zinc-950 border-zinc-800 text-zinc-100" data-testid="new-project-dialog">
                <DialogHeader>
                  <DialogTitle className="font-heading">Novo Projeto</DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-2">
                  <div>
                    <label className="text-xs font-mono text-zinc-400 mb-1 block">NOME</label>
                    <Input
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Ex.: Residência Alameda"
                      className="bg-zinc-900 border-zinc-800"
                      data-testid="new-project-name-input"
                      autoFocus
                    />
                  </div>
                  <div>
                    <label className="text-xs font-mono text-zinc-400 mb-1 block">DESCRIÇÃO</label>
                    <Textarea
                      value={desc}
                      onChange={(e) => setDesc(e.target.value)}
                      placeholder="Opcional"
                      className="bg-zinc-900 border-zinc-800"
                      data-testid="new-project-desc-input"
                    />
                  </div>
                </div>
                <DialogFooter>
                  <Button variant="ghost" onClick={() => setOpenNew(false)} data-testid="new-project-cancel-btn">Cancelar</Button>
                  <Button className="bg-blue-600 hover:bg-blue-500" onClick={createProject} data-testid="new-project-create-btn">
                    Criar e Abrir
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>
        </div>

        {/* Grid */}
        {loading ? (
          <div className="text-center py-24 text-zinc-500 font-mono text-sm">Carregando…</div>
        ) : projects.length === 0 ? (
          <div className="text-center py-24" data-testid="empty-state">
            <Building2 size={40} className="mx-auto mb-4 text-zinc-700" />
            <p className="text-zinc-400 mb-1">Nenhum projeto ainda</p>
            <p className="font-mono text-xs text-zinc-600 mb-6">Clique em "Novo Projeto" ou carregue o exemplo</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" data-testid="projects-grid">
            {projects.map((p) => (
              <div
                key={p.id}
                onClick={() => navigate(`/editor/${p.id}`)}
                className="group cursor-pointer bg-zinc-900 border border-zinc-800 hover:border-blue-600 rounded p-5 transition-colors"
                data-testid={`project-card-${p.id}`}
              >
                <div className="flex items-start justify-between mb-3">
                  <Building2 size={18} className="text-blue-500 group-hover:text-blue-400" />
                  <button
                    onClick={(e) => deleteProject(p.id, e)}
                    className="opacity-0 group-hover:opacity-100 text-zinc-500 hover:text-red-400"
                    data-testid={`delete-project-${p.id}`}
                    aria-label="Excluir"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
                <div className="font-heading text-base text-zinc-100 mb-1 truncate">{p.name}</div>
                <div className="text-xs text-zinc-500 line-clamp-2 min-h-[32px]">{p.description || "—"}</div>
                <div className="mt-4 pt-3 border-t border-zinc-800 flex items-center justify-between">
                  <span className="font-mono text-[10px] text-zinc-600">
                    {new Date(p.updated_at).toLocaleString("pt-BR")}
                  </span>
                  <span className="font-mono text-[10px] text-blue-400 opacity-0 group-hover:opacity-100">
                    ABRIR →
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="mt-16 pt-6 border-t border-zinc-800 font-mono text-[10px] text-zinc-600 text-center">
          AURION BIM · Vesta · Lares · Naiade · Saturno · Powered by ProjectStore
        </div>
      </div>
    </div>
  );
}
