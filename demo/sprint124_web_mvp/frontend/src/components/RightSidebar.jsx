import { useEffect, useState } from "react";
import axios from "axios";
import { useProjectStore, API } from "@/store/projectStore";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function RightSidebar() {
  const activeModule = useProjectStore((s) => s.activeModule);
  return (
    <aside
      className="w-80 h-full bg-zinc-950 border-l border-zinc-800 flex-shrink-0 flex flex-col"
      data-testid="right-sidebar"
    >
      <div className="px-4 py-3 border-b border-zinc-800">
        <div className="font-mono text-[10px] text-zinc-500 uppercase tracking-wider">Módulo Ativo</div>
        <div className="font-heading text-base text-zinc-100">{titleOf(activeModule)}</div>
      </div>
      <ScrollArea className="flex-1">
        {activeModule === "vesta" && <VestaPanel />}
        {activeModule === "lares" && <CatalogPanel endpoint="/catalog/lares" testIdPrefix="lares" />}
        {activeModule === "naiade" && <CatalogPanel endpoint="/catalog/naiade" testIdPrefix="naiade" />}
        {activeModule === "saturno" && <SaturnoPanel />}
      </ScrollArea>
      <PropertiesPanel />
    </aside>
  );
}

function titleOf(m) {
  return {
    vesta: "Vesta — Arquitetura",
    lares: "Lares — Mobiliário",
    naiade: "Naiade — Área Externa",
    saturno: "Saturno — Quantitativos",
  }[m] || m;
}

// ---- Vesta panel: instructions + counts ----
function VestaPanel() {
  const data = useProjectStore((s) => s.data);
  return (
    <div className="p-4 space-y-4">
      <p className="text-xs text-zinc-400 leading-relaxed">
        Selecione uma ferramenta acima:{" "}
        <span className="text-zinc-100 font-mono">Parede</span>,{" "}
        <span className="text-zinc-100 font-mono">Porta</span> ou{" "}
        <span className="text-zinc-100 font-mono">Janela</span>. Clique em dois pontos para criar uma parede;
        clique próximo a uma parede para inserir portas/janelas.
      </p>
      <div className="space-y-1 border-t border-zinc-800 pt-3">
        <StatRow label="PAREDES" value={data.walls.length} testId="stat-walls" />
        <StatRow label="PORTAS" value={data.doors.length} testId="stat-doors" />
        <StatRow label="JANELAS" value={data.windows.length} testId="stat-windows" />
      </div>
    </div>
  );
}

function StatRow({ label, value, testId }) {
  return (
    <div className="flex items-center justify-between text-xs" data-testid={testId}>
      <span className="font-mono text-zinc-500">{label}</span>
      <span className="font-mono text-zinc-100">{value}</span>
    </div>
  );
}

// ---- Lares / Naiade catalog ----
function CatalogPanel({ endpoint, testIdPrefix }) {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const setActiveFamily = useProjectStore((s) => s.setActiveFamily);
  const activeFamily = useProjectStore((s) => s.activeFamily);

  useEffect(() => {
    let cancel = false;
    axios.get(`${API}${endpoint}`).then((r) => { if (!cancel) setItems(r.data); });
    return () => { cancel = true; };
  }, [endpoint]);

  const filtered = items.filter(
    (it) =>
      it.family.toLowerCase().includes(q.toLowerCase()) ||
      it.type.toLowerCase().includes(q.toLowerCase())
  );

  const grouped = filtered.reduce((acc, it) => {
    (acc[it.family] ||= []).push(it);
    return acc;
  }, {});

  return (
    <div className="p-3 space-y-3">
      <Input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Buscar família…"
        className="h-8 bg-zinc-900 border-zinc-800 text-zinc-100 text-xs"
        data-testid={`${testIdPrefix}-search`}
      />
      {Object.entries(grouped).map(([fam, list]) => (
        <div key={fam}>
          <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500 mb-1.5 px-1">
            {fam}
          </div>
          <div className="space-y-1">
            {list.map((it) => {
              const isActive = activeFamily?.id === it.id;
              return (
                <button
                  key={it.id}
                  onClick={() => setActiveFamily(it)}
                  className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-left transition-colors border ${
                    isActive
                      ? "bg-blue-950 border-blue-700 text-blue-100"
                      : "bg-zinc-900 border-zinc-800 text-zinc-300 hover:bg-zinc-800"
                  }`}
                  data-testid={`${testIdPrefix}-item-${it.id}`}
                >
                  <div
                    className="w-6 h-6 rounded-sm flex-shrink-0"
                    style={{ background: it.color }}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="text-xs truncate">{it.type}</div>
                    <div className="font-mono text-[10px] text-zinc-500">
                      {it.w}×{it.h} cm
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      ))}
      {activeFamily && (
        <div className="text-[11px] text-blue-300 font-mono border-t border-zinc-800 pt-2">
          → Clique no canvas para posicionar “{activeFamily.type}”
        </div>
      )}
    </div>
  );
}

// ---- Saturno panel ----
function SaturnoPanel() {
  const projectId = useProjectStore((s) => s.projectId);
  const data = useProjectStore((s) => s.data);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      // salvar antes para garantir dados atualizados
      await useProjectStore.getState().saveProject();
      const r = await axios.get(`${API}/projects/${projectId}/saturno`);
      setReport(r.data);
      toast.success("Relatório gerado", { description: "Saturno computou quantidades e orçamento" });
    } catch (e) {
      toast.error("Erro ao gerar relatório", { description: String(e.message || e) });
    } finally { setLoading(false); }
  };

  // auto-recalcula quando muda data (mas sem persistir)
  useEffect(() => { setReport(null); }, [data]);

  return (
    <div className="p-4 space-y-3">
      <p className="text-xs text-zinc-400 leading-relaxed">
        Gera área construída, quantitativos e orçamento demonstrativo baseado no modelo BIM.
      </p>
      <Button
        onClick={run}
        disabled={loading}
        className="w-full bg-blue-600 hover:bg-blue-500 text-white h-8"
        data-testid="saturno-generate-btn"
      >
        {loading ? "Calculando…" : "Gerar Relatório"}
      </Button>

      {report && (
        <div className="space-y-4 pt-2 border-t border-zinc-800">
          <div>
            <div className="font-mono text-[10px] uppercase text-zinc-500 mb-1.5">Quantitativos</div>
            <div className="space-y-1" data-testid="saturno-quantities">
              {Object.entries(report.quantities).map(([k, v]) => (
                <div key={k} className="flex justify-between text-[11px] font-mono">
                  <span className="text-zinc-400">{k}</span>
                  <span className="text-zinc-100">{v}</span>
                </div>
              ))}
            </div>
          </div>
          <div>
            <div className="font-mono text-[10px] uppercase text-zinc-500 mb-1.5">Orçamento Demonstrativo</div>
            <div className="space-y-1" data-testid="saturno-budget">
              {report.budget.items.map((it) => (
                <div key={it.item} className="flex justify-between text-[11px] font-mono border-b border-zinc-900 py-1">
                  <span className="text-zinc-400 truncate max-w-[55%]">{it.item}</span>
                  <span className="text-zinc-100">R$ {it.total.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}</span>
                </div>
              ))}
              <div className="flex justify-between text-xs font-mono pt-2 border-t border-blue-800">
                <span className="text-blue-300">TOTAL</span>
                <span className="text-blue-200 font-semibold" data-testid="saturno-total">
                  R$ {report.budget.total.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---- Selected element properties ----
function PropertiesPanel() {
  const selectedId = useProjectStore((s) => s.selectedId);
  const data = useProjectStore((s) => s.data);
  const updateInstance = useProjectStore((s) => s.updateInstance);
  const deleteElement = useProjectStore((s) => s.deleteElement);

  if (!selectedId) return null;

  // find element
  const finders = [
    ["walls", "Parede"], ["doors", "Porta"], ["windows", "Janela"],
    ["furniture", "Mobiliário"], ["pools", "Piscina"], ["decks", "Deck"], ["outdoor", "Externo"],
  ];
  let element = null;
  let kind = null;
  for (const [k, label] of finders) {
    const found = data[k].find((x) => x.id === selectedId);
    if (found) { element = found; kind = label; break; }
  }
  if (!element) return null;

  return (
    <div className="border-t border-zinc-800 bg-zinc-900/50 p-3 space-y-2" data-testid="properties-panel">
      <div className="flex items-center justify-between">
        <div className="font-mono text-[10px] uppercase text-blue-400">Propriedades</div>
        <Button
          size="sm"
          variant="ghost"
          className="h-6 text-red-400 hover:text-red-300 hover:bg-red-950 text-xs px-2"
          onClick={() => deleteElement(selectedId)}
          data-testid="prop-delete-btn"
        >
          Excluir
        </Button>
      </div>
      <div className="prop-row"><span className="label">TIPO</span><span className="text-zinc-100 text-xs">{kind}</span></div>
      <div className="prop-row"><span className="label">ID</span><span className="font-mono text-[10px] text-zinc-400 truncate">{element.id}</span></div>
      {element.w !== undefined && (
        <>
          <div className="prop-row">
            <span className="label">LARGURA</span>
            <Input
              type="number"
              defaultValue={element.w}
              className="h-7 bg-zinc-900 border-zinc-800 text-xs"
              onBlur={(e) => updateInstance(selectedId, { w: Number(e.target.value) })}
              data-testid="prop-width"
            />
          </div>
          <div className="prop-row">
            <span className="label">ALTURA</span>
            <Input
              type="number"
              defaultValue={element.h}
              className="h-7 bg-zinc-900 border-zinc-800 text-xs"
              onBlur={(e) => updateInstance(selectedId, { h: Number(e.target.value) })}
              data-testid="prop-height"
            />
          </div>
          <div className="prop-row">
            <span className="label">ROTAÇÃO</span>
            <Input
              type="number"
              defaultValue={element.rotation || 0}
              className="h-7 bg-zinc-900 border-zinc-800 text-xs"
              onBlur={(e) => updateInstance(selectedId, { rotation: Number(e.target.value) })}
              data-testid="prop-rotation"
            />
          </div>
        </>
      )}
      {element.thickness !== undefined && (
        <div className="prop-row">
          <span className="label">ESPESSURA</span>
          <Input
            type="number"
            defaultValue={element.thickness}
            className="h-7 bg-zinc-900 border-zinc-800 text-xs"
            onBlur={(e) => updateInstance(selectedId, { thickness: Number(e.target.value) })}
            data-testid="prop-thickness"
          />
        </div>
      )}
    </div>
  );
}
