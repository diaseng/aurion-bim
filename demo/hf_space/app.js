const CANVAS = { width: 960, height: 640 }

const modules = {
  vesta: {
    name: "Vesta",
    subtitle: "arquitetura",
    hero: "Inserir primeira parede",
    icon: "W",
    items: [
      { id: "wall", name: "Parede ABNT", size: "14 cm", tone: "wall", kind: "wall" },
      { id: "door", name: "Porta 80", size: "0.80 x 2.10 m", tone: "wood", kind: "door" },
      { id: "window", name: "Janela 120", size: "1.20 x 1.10 m", tone: "glass", kind: "window" },
      { id: "slab", name: "Laje", size: "12 cm", tone: "concrete", kind: "slab" },
    ],
    base: [
      { id: "w1", kind: "wall", x1: 160, y1: 140, x2: 800, y2: 140, label: "parede cortada" },
      { id: "w2", kind: "wall", x1: 800, y1: 140, x2: 800, y2: 500, label: "parede cortada" },
      { id: "w3", kind: "wall", x1: 800, y1: 500, x2: 160, y2: 500, label: "parede cortada" },
      { id: "w4", kind: "wall", x1: 160, y1: 500, x2: 160, y2: 140, label: "parede cortada" },
      { id: "d1", kind: "door", x: 705, y: 500, rotation: 0, label: "porta" },
      { id: "j1", kind: "window", x: 480, y: 140, rotation: 0, label: "janela" },
    ],
    validations: ["2D inicial", "CUT_HEIGHT 1.20 m", "3D separado"],
  },
  lares: {
    name: "Lares",
    subtitle: "interiores",
    hero: "Inserir primeiro movel",
    icon: "S",
    items: [
      { id: "sofa", name: "Sofa 3 lugares", size: "210 x 90 cm", tone: "fabric", kind: "furniture" },
      { id: "armchair", name: "Poltrona", size: "82 x 78 cm", tone: "wood", kind: "furniture" },
      { id: "table", name: "Mesa centro", size: "120 x 60 cm", tone: "wood", kind: "furniture" },
      { id: "rug", name: "Tapete", size: "200 x 160 cm", tone: "fabric", kind: "rug" },
    ],
    base: [
      { id: "room", kind: "room", x: 160, y: 130, width: 640, height: 380, label: "ambiente" },
      { id: "sofa-base", kind: "furniture", x: 430, y: 250, width: 260, height: 92, label: "sofa" },
      { id: "table-base", kind: "furniture", x: 470, y: 365, width: 150, height: 70, label: "mesa" },
    ],
    validations: ["circulacao livre", "catalogo visual", "sem backend pesado"],
  },
  naiade: {
    name: "Naiade",
    subtitle: "piscinas",
    hero: "Inserir piscina",
    icon: "P",
    items: [
      { id: "pool", name: "Piscina retangular", size: "7.00 x 3.00 m", tone: "water", kind: "pool" },
      { id: "spa", name: "Spa", size: "2.20 x 2.20 m", tone: "water", kind: "pool" },
      { id: "deck", name: "Deck madeira", size: "modular", tone: "wood", kind: "deck" },
      { id: "edge", name: "Borda", size: "antiderrapante", tone: "concrete", kind: "edge" },
    ],
    base: [
      { id: "terrain", kind: "terrain", x: 110, y: 95, width: 740, height: 470, label: "terreno" },
      { id: "deck-base", kind: "deck", x: 270, y: 225, width: 390, height: 205, label: "deck" },
      { id: "pool-base", kind: "pool", x: 300, y: 250, width: 330, height: 155, label: "piscina" },
    ],
    validations: ["preview imediato", "edicao 2D", "visualizacao 3D"],
  },
}

const state = {
  moduleId: "vesta",
  view: "2d",
  tool: "insert",
  activeItemId: "wall",
  selectedId: null,
  placed: [],
}

const dom = {
  tabs: document.querySelector("#module-tabs"),
  catalog: document.querySelector("#catalog-grid"),
  search: document.querySelector("#catalog-search"),
  svg: document.querySelector("#plan-svg"),
  plan: document.querySelector("#plan-view"),
  three: document.querySelector("#three-view"),
  hero: document.querySelector("#hero-card"),
  heroTitle: document.querySelector("#hero-title"),
  heroIcon: document.querySelector("#hero-icon"),
  heroAction: document.querySelector("#hero-action"),
  context: document.querySelector("#context-block"),
  properties: document.querySelector("#properties-list"),
  validation: document.querySelector("#validation-list"),
  status: document.querySelector("#status-text"),
  cursor: document.querySelector("#cursor-readout"),
  reset: document.querySelector("#reset-button"),
}

function activeModule() {
  return modules[state.moduleId]
}

function activeItem() {
  return activeModule().items.find((item) => item.id === state.activeItemId) || activeModule().items[0]
}

function allElements() {
  return [...activeModule().base, ...state.placed.filter((item) => item.moduleId === state.moduleId)]
}

function svgEl(name, attrs = {}) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", name)
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, String(value)))
  return el
}

function setStatus(text) {
  dom.status.textContent = text
}

function renderTabs() {
  dom.tabs.innerHTML = ""
  Object.entries(modules).forEach(([id, module]) => {
    const button = document.createElement("button")
    button.className = id === state.moduleId ? "module-tab active" : "module-tab"
    button.innerHTML = `<strong>${module.name}</strong><span>${module.subtitle}</span>`
    button.addEventListener("click", () => {
      state.moduleId = id
      state.activeItemId = module.items[0].id
      state.selectedId = null
      setStatus(`${module.name} pronto`)
      render()
    })
    dom.tabs.appendChild(button)
  })
}

function renderCatalog() {
  const query = dom.search.value.trim().toLowerCase()
  dom.catalog.innerHTML = ""
  activeModule()
    .items.filter((item) => item.name.toLowerCase().includes(query))
    .forEach((item) => {
      const button = document.createElement("button")
      button.className = item.id === state.activeItemId ? "catalog-card active" : "catalog-card"
      button.innerHTML = `
        <span class="thumb ${item.tone}">${activeModule().icon}</span>
        <span class="item-name">${item.name}</span>
        <span class="item-size">${item.size}</span>
      `
      button.addEventListener("click", () => {
        state.activeItemId = item.id
        setStatus(`${item.name} ativo`)
        render()
      })
      dom.catalog.appendChild(button)
    })
}

function renderRoom(element) {
  const group = svgEl("g", { class: "shape room-shape" })
  group.appendChild(svgEl("rect", {
    x: element.x,
    y: element.y,
    width: element.width,
    height: element.height,
    rx: 2,
  }))
  return group
}

function renderWall(element) {
  const group = svgEl("g", { class: selectedClass(element, "shape wall-shape") })
  group.appendChild(svgEl("line", {
    x1: element.x1,
    y1: element.y1,
    x2: element.x2,
    y2: element.y2,
    class: "wall-line cut",
  }))
  return group
}

function renderDoor(element) {
  const group = svgEl("g", { class: selectedClass(element, "shape opening-shape") })
  const x = element.x
  const y = element.y
  group.appendChild(svgEl("line", { x1: x - 38, y1: y, x2: x + 38, y2: y, class: "opening-gap" }))
  group.appendChild(svgEl("line", { x1: x - 38, y1: y, x2: x - 38, y2: y - 72, class: "door-leaf" }))
  group.appendChild(svgEl("path", { d: `M ${x - 38} ${y} A 72 72 0 0 1 ${x + 34} ${y - 68}`, class: "door-arc" }))
  return group
}

function renderWindow(element) {
  const group = svgEl("g", { class: selectedClass(element, "shape opening-shape") })
  const x = element.x
  const y = element.y
  group.appendChild(svgEl("line", { x1: x - 56, y1: y, x2: x + 56, y2: y, class: "opening-gap" }))
  group.appendChild(svgEl("line", { x1: x - 56, y1: y, x2: x + 56, y2: y, class: "window-line" }))
  group.appendChild(svgEl("line", { x1: x - 56, y1: y + 7, x2: x + 56, y2: y + 7, class: "window-line thin" }))
  return group
}

function renderBox(element) {
  const group = svgEl("g", { class: selectedClass(element, `shape box-shape ${element.kind}`) })
  group.appendChild(svgEl("rect", {
    x: element.x - element.width / 2,
    y: element.y - element.height / 2,
    width: element.width,
    height: element.height,
    rx: 5,
  }))
  const text = svgEl("text", { x: element.x, y: element.y + 4, "text-anchor": "middle" })
  text.textContent = element.label
  group.appendChild(text)
  return group
}

function selectedClass(element, base) {
  return element.id === state.selectedId ? `${base} selected` : base
}

function renderPlan() {
  dom.svg.innerHTML = ""
  const defs = svgEl("defs")
  const grid = svgEl("pattern", { id: "grid", width: 32, height: 32, patternUnits: "userSpaceOnUse" })
  grid.appendChild(svgEl("path", { d: "M 32 0 L 0 0 0 32", fill: "none", stroke: "#dbe3ef", "stroke-width": "1" }))
  defs.appendChild(grid)
  dom.svg.appendChild(defs)
  dom.svg.appendChild(svgEl("rect", { width: CANVAS.width, height: CANVAS.height, fill: "url(#grid)" }))

  allElements().forEach((element) => {
    let node
    if (element.kind === "wall") node = renderWall(element)
    else if (element.kind === "door") node = renderDoor(element)
    else if (element.kind === "window") node = renderWindow(element)
    else if (element.kind === "room") node = renderRoom(element)
    else node = renderBox(element)
    node.dataset.id = element.id
    node.addEventListener("click", (event) => {
      event.stopPropagation()
      state.selectedId = element.id
      setStatus(`${element.label || element.kind} selecionado`)
      renderInspector()
      renderPlan()
    })
    dom.svg.appendChild(node)
  })
}

function renderInspector() {
  const selected = allElements().find((item) => item.id === state.selectedId)
  const module = activeModule()
  dom.context.innerHTML = `
    <strong>${module.name}</strong>
    <span>${module.subtitle}</span>
    <span>${state.view.toUpperCase()} ativo</span>
  `
  dom.properties.innerHTML = ""
  const rows = selected
    ? [
        ["Elemento", selected.label || selected.kind],
        ["ID", selected.id],
        ["Modulo", module.name],
      ]
    : [
        ["Item ativo", activeItem().name],
        ["Modo", state.tool],
        ["Vista", state.view.toUpperCase()],
      ]
  rows.forEach(([label, value]) => {
    const dt = document.createElement("dt")
    const dd = document.createElement("dd")
    dt.textContent = label
    dd.textContent = value
    dom.properties.appendChild(dt)
    dom.properties.appendChild(dd)
  })

  dom.validation.innerHTML = ""
  module.validations.forEach((item) => {
    const li = document.createElement("li")
    li.textContent = item
    dom.validation.appendChild(li)
  })
}

function renderHero() {
  const module = activeModule()
  const hasPlaced = state.placed.some((item) => item.moduleId === state.moduleId)
  dom.hero.classList.toggle("hidden", hasPlaced || state.view !== "2d")
  dom.heroTitle.textContent = module.hero
  dom.heroIcon.textContent = module.icon
}

function setView(view) {
  state.view = view
  document.querySelectorAll(".view-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view)
  })
  dom.plan.classList.toggle("hidden", view !== "2d")
  dom.three.classList.toggle("hidden", view !== "3d")
  setStatus(view === "2d" ? "Edicao 2D" : "Visualizacao 3D")
  renderHero()
  renderInspector()
}

function placeActiveItem(point) {
  const item = activeItem()
  const id = `${state.moduleId}_${item.id}_${Date.now().toString(36)}`
  let element
  if (item.kind === "wall") {
    element = { id, moduleId: state.moduleId, kind: "wall", x1: point.x - 90, y1: point.y, x2: point.x + 90, y2: point.y, label: item.name }
  } else if (item.kind === "door") {
    element = { id, moduleId: state.moduleId, kind: "door", x: point.x, y: point.y, label: item.name }
  } else if (item.kind === "window") {
    element = { id, moduleId: state.moduleId, kind: "window", x: point.x, y: point.y, label: item.name }
  } else {
    const width = item.kind === "pool" ? 260 : item.kind === "deck" ? 330 : 150
    const height = item.kind === "pool" ? 120 : item.kind === "deck" ? 170 : 82
    element = { id, moduleId: state.moduleId, kind: item.kind, x: point.x, y: point.y, width, height, label: item.name }
  }
  state.placed.push(element)
  state.selectedId = id
  setStatus(`${item.name} inserido`)
  render()
}

function pointerInSvg(event) {
  const rect = dom.svg.getBoundingClientRect()
  return {
    x: ((event.clientX - rect.left) / rect.width) * CANVAS.width,
    y: ((event.clientY - rect.top) / rect.height) * CANVAS.height,
  }
}

function render() {
  renderTabs()
  renderCatalog()
  renderPlan()
  renderHero()
  renderInspector()
  setView(state.view)
}

dom.svg.addEventListener("click", (event) => {
  if (state.view !== "2d") return
  if (state.tool === "insert") {
    placeActiveItem(pointerInSvg(event))
    return
  }
  state.selectedId = null
  setStatus("Canvas pronto")
  render()
})

dom.svg.addEventListener("mousemove", (event) => {
  const point = pointerInSvg(event)
  dom.cursor.textContent = `X ${(point.x / 32).toFixed(2)} m Y ${(point.y / 32).toFixed(2)} m`
})

document.querySelectorAll(".view-button").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view))
})

document.querySelectorAll(".tool-button").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tool-button").forEach((item) => item.classList.remove("active"))
    button.classList.add("active")
    state.tool = button.dataset.tool
    setStatus(`${button.textContent} ativo`)
  })
})

dom.search.addEventListener("input", renderCatalog)
dom.heroAction.addEventListener("click", () => placeActiveItem({ x: 480, y: 320 }))
dom.reset.addEventListener("click", () => {
  state.placed = []
  state.selectedId = null
  state.view = "2d"
  setStatus("Sessao limpa")
  render()
})

render()
