import { useProjectStore } from "@/store/projectStore";
import {
  Home, Sofa, Waves, Calculator,
  Wrench, Zap, Flame, Sparkles, Brain,
  Trees, Trophy, Rocket,
} from "lucide-react";

const CORE = [
  { id: "vesta", name: "Vesta", desc: "Arquitetura", icon: Home },
  { id: "lares", name: "Lares", desc: "Mobiliário", icon: Sofa },
  { id: "naiade", name: "Naiade", desc: "Área externa", icon: Waves },
  { id: "saturno", name: "Saturno", desc: "Quantitativos", icon: Calculator },
];

const ENG = [
  { id: "jupiter", name: "Jupiter", desc: "Estrutural", icon: Wrench },
  { id: "netuno", name: "Netuno", desc: "Hidráulica", icon: Sparkles },
  { id: "vulcano", name: "Vulcano", desc: "Elétrica", icon: Zap },
];

const IA = [
  { id: "mercurio", name: "Mercurio", desc: "Automação", icon: Flame },
  { id: "minerva", name: "Minerva", desc: "IA Assistente", icon: Brain },
];

const EXP = [
  { id: "flora", name: "Flora", desc: "Paisagismo", icon: Trees },
  { id: "stadium", name: "Stadium", desc: "Grandes obras", icon: Trophy },
  { id: "apolo", name: "Apolo", desc: "Fachada 3D", icon: Rocket },
];

const Group = ({ title, items, activeModule, setActiveModule, planned }) => (
  <div className="mb-3">
    <div className="px-3 py-1.5 text-[10px] font-mono uppercase tracking-wider text-zinc-500">
      {title}
    </div>
    {items.map((m) => {
      const Icon = m.icon;
      const isActive = activeModule === m.id;
      return (
        <div
          key={m.id}
          className={`module-row ${isActive ? "active" : ""} ${planned ? "planned" : ""}`}
          onClick={() => !planned && setActiveModule(m.id)}
          data-testid={`module-${m.id}`}
        >
          <Icon size={16} strokeWidth={1.75} />
          <div className="flex-1">
            <div className="font-heading text-[13px] leading-tight">{m.name}</div>
            <div className="text-[10px] text-zinc-500 leading-tight">{m.desc}</div>
          </div>
          {planned && <span className="chip-planned" data-testid={`chip-${m.id}`}>PLANNED</span>}
        </div>
      );
    })}
  </div>
);

export default function LeftSidebar() {
  const activeModule = useProjectStore((s) => s.activeModule);
  const setActiveModule = useProjectStore((s) => s.setActiveModule);

  return (
    <aside
      className="w-56 h-full bg-zinc-950 border-r border-zinc-800 overflow-y-auto no-select flex-shrink-0"
      data-testid="left-sidebar"
    >
      <div className="px-4 py-4 border-b border-zinc-800">
        <div className="font-heading text-lg text-zinc-100 tracking-tight">AURION BIM</div>
        <div className="font-mono text-[10px] text-zinc-500">SPRINT 124 · v1.24</div>
      </div>

      <div className="py-2">
        <Group title="CORE" items={CORE} activeModule={activeModule} setActiveModule={setActiveModule} />
        <Group title="ENGENHARIA" items={ENG} activeModule={activeModule} setActiveModule={setActiveModule} planned />
        <Group title="INTELIGÊNCIA" items={IA} activeModule={activeModule} setActiveModule={setActiveModule} planned />
        <Group title="EXPANSÃO" items={EXP} activeModule={activeModule} setActiveModule={setActiveModule} planned />
      </div>
    </aside>
  );
}
