const graph = document.querySelector("#network");
const groups = Array.from(graph.querySelectorAll("[data-topic]"));
const nodes = new Map(
  Array.from(graph.querySelectorAll(".graph-node"), (node) => [node.dataset.id, node]),
);
const edges = Array.from(graph.querySelectorAll("#network-edges line"));
const filters = Array.from(document.querySelectorAll("[data-filter]"));
const summary = document.querySelector("#graph-summary");
const focus = document.querySelector("#graph-focus");
const showAll = document.querySelector("#show-all");
const tools = document.querySelector(".graph-tools");
const { coordinates, metrics, sizes } = JSON.parse(document.querySelector("#network-data").textContent);
const layoutSelect = document.querySelector("#graph-layout");
const sizeSelect = document.querySelector("#graph-size");
const sizeDescription = document.querySelector("#size-description");
const { x, y, width, height } = graph.viewBox.baseVal;
const bounds = { x, y, width, height };
const metricDescriptions = {
  degree: "Degree counts an article’s direct connections.",
  betweenness: "Betweenness measures how often an article lies on shortest paths between other articles.",
  pagerank: "PageRank gives higher scores to articles connected to other highly ranked articles.",
};
let selected = null;
let hovered = null;
let focused = null;
let drag = null;

function setView({ x, y, width, height }) {
  graph.setAttribute("viewBox", [x, y, width, height].join(" "));
}

function fitView() {
  if (!selected) {
    setView(bounds);
    return;
  }
  const box = selected.getBBox();
  const width = Math.max(360, box.width + 110, (box.height + 110) * bounds.width / bounds.height);
  const height = width * bounds.height / bounds.width;
  setView({
    x: box.x + (box.width - width) / 2,
    y: box.y + (box.height - height) / 2,
    width,
    height,
  });
}

function zoom(factor) {
  const { x, y, width, height } = graph.viewBox.baseVal;
  const nextWidth = Math.max(115, Math.min(1500, width * factor));
  const nextHeight = height * nextWidth / width;
  setView({
    x: x + (width - nextWidth) / 2,
    y: y + (height - nextHeight) / 2,
    width: nextWidth,
    height: nextHeight,
  });
}

function updatePositions() {
  const positions = coordinates[layoutSelect.value];
  for (const [id, node] of nodes) {
    const [x, y] = positions[id];
    for (const circle of node.querySelectorAll("circle")) {
      circle.setAttribute("cx", x);
      circle.setAttribute("cy", y);
    }
  }
  for (const edge of edges) {
    const [x1, y1] = positions[edge.dataset.source];
    const [x2, y2] = positions[edge.dataset.target];
    edge.setAttribute("x1", x1);
    edge.setAttribute("y1", y1);
    edge.setAttribute("x2", x2);
    edge.setAttribute("y2", y2);
  }
  fitView();
}

function updateSizes() {
  const scores = sizes[sizeSelect.value];
  for (const [id, node] of nodes) {
    const radius = scores[id];
    node.querySelector(".node-dot").setAttribute("r", radius);
    node.querySelector(".node-hit").setAttribute("r", radius + 4);
  }
  sizeDescription.textContent = metricDescriptions[sizeSelect.value];
  highlight();
}

function highlight() {
  const active = hovered ?? focused;
  const nearby = new Set();
  if (active) nearby.add(active.dataset.id);

  for (const edge of edges) {
    const { source, target } = edge.dataset;
    const connected = active && !edge.classList.contains("is-filtered")
      && (source === active.dataset.id || target === active.dataset.id);
    edge.classList.toggle("is-connected", Boolean(connected));
    if (connected) {
      nearby.add(source);
      nearby.add(target);
    }
  }
  for (const [id, node] of nodes) {
    node.classList.toggle("is-muted", Boolean(active) && !nearby.has(id));
    node.classList.toggle("is-active", node === active);
  }
  graph.classList.toggle("has-highlight", Boolean(active));
  focus.hidden = !active;
  if (!active) {
    focus.textContent = "";
    return;
  }
  const metric = sizeSelect.value;
  const value = metrics[metric][active.dataset.id];
  const score = metric === "degree" ? value : value.toFixed(4);
  const label = sizeSelect.selectedOptions[0].textContent;
  focus.textContent = `${active.getAttribute("aria-label")} · ${active.parentElement.dataset.label} · ${label} ${score}`;
}

function filter(topic) {
  selected = groups.find((group) => group.dataset.topic === topic) ?? null;
  const visible = selected
    ? new Set(Array.from(selected.querySelectorAll(".graph-node"), (node) => node.dataset.id))
    : new Set(nodes.keys());

  for (const group of groups) {
    group.classList.toggle("is-filtered", Boolean(selected) && group !== selected);
  }
  let connections = 0;
  for (const edge of edges) {
    const shown = visible.has(edge.dataset.source) && visible.has(edge.dataset.target);
    edge.classList.toggle("is-filtered", !shown);
    connections += Number(shown);
  }
  for (const button of filters) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === selected?.dataset.topic));
  }

  summary.textContent = `${selected ? `${selected.dataset.label} · ` : ""}${visible.size} articles · ${connections} connections`;
  showAll.disabled = !selected;
  hovered = null;
  focused = null;
  highlight();
  fitView();
}

for (const button of filters) {
  button.disabled = false;
  button.addEventListener("click", () => {
    filter(button.dataset.filter === selected?.dataset.topic ? null : button.dataset.filter);
  });
}
showAll.addEventListener("click", () => {
  filters.find((button) => button.dataset.filter === selected?.dataset.topic)?.focus();
  filter(null);
});
tools.addEventListener("click", (event) => {
  const action = event.target.dataset.zoom;
  if (action === "reset") fitView();
  if (action === "in") zoom(0.75);
  if (action === "out") zoom(1 / 0.75);
});

for (const node of nodes.values()) {
  node.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "touch") return;
    hovered = node;
    highlight();
  });
  node.addEventListener("pointerleave", () => {
    hovered = null;
    highlight();
  });
  node.addEventListener("focus", () => {
    focused = node;
    highlight();
  });
  node.addEventListener("blur", () => {
    focused = null;
    highlight();
  });
}

graph.addEventListener("wheel", (event) => {
  if (!(event.ctrlKey || event.metaKey)) return;
  event.preventDefault();
  zoom(event.deltaY < 0 ? 0.9 : 1 / 0.9);
}, { passive: false });

graph.addEventListener("pointerdown", (event) => {
  if (!event.isPrimary || event.button !== 0 || event.target.closest(".graph-node")) return;
  const matrix = graph.getScreenCTM();
  if (!matrix) return;
  const { x, y, width, height } = graph.viewBox.baseVal;
  drag = { x, y, width, height, clientX: event.clientX, clientY: event.clientY, scale: matrix.a };
  graph.setPointerCapture(event.pointerId);
  graph.classList.add("is-dragging");
});

graph.addEventListener("pointermove", (event) => {
  if (!drag || !graph.hasPointerCapture(event.pointerId)) return;
  setView({
    x: drag.x - (event.clientX - drag.clientX) / drag.scale,
    y: drag.y - (event.clientY - drag.clientY) / drag.scale,
    width: drag.width,
    height: drag.height,
  });
});

graph.addEventListener("lostpointercapture", () => {
  drag = null;
  graph.classList.remove("is-dragging");
});

layoutSelect.addEventListener("change", updatePositions);
sizeSelect.addEventListener("change", updateSizes);
updatePositions();
updateSizes();
filter(null);
document.querySelector(".graph-options").hidden = false;
showAll.hidden = false;
tools.hidden = false;
document.querySelector("#filter-instructions").hidden = false;
