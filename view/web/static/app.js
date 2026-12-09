import { colors, drawIntersection, drawPlot, indexArrivals, lastEvent, queueSeries } from "./graphics.js";
import { initVariables } from "./variables.js";

const $ = id => document.getElementById(id);
const configForm = $("configuration");
const scenarioSelect = $("scenario");
const policyButtons = [$("view-a"), $("view-b")];
const tabs = [$("tab-reproducir"), $("tab-comparar"), $("tab-variables")];
const jumpButtons = [...document.querySelectorAll("[data-jump]")];
const state = {
  config: null, run: null, applied: null, reference: null, comparison: null,
  comparing: false, estimatingDefault: true, simulating: false, tab: 0, plan: 0,
  time: 61200, index: 0, playing: false, frame: 0, lastFrame: 0, queuePlot: null,
};

const number = (value, digits = 0) => value.toLocaleString("es-EC", { maximumFractionDigits: digits });

function clock(seconds, short = false) {
  const total = Math.floor(seconds + 1e-8);
  const hour = Math.floor(total / 3600);
  const minute = Math.floor(total % 3600 / 60);
  const second = total % 60;
  return [hour, minute, ...(short ? [] : [second])].map(part => String(part).padStart(2, "0")).join(":");
}

function eventClock(seconds) {
  const milliseconds = Math.round(seconds * 1000);
  const fraction = milliseconds % 1000;
  return clock(milliseconds / 1000) + (fraction ? "," + String(fraction).padStart(3, "0") : "");
}

function status(element, text, error = false) {
  element.textContent = text;
  element.toggleAttribute("data-error", error);
}

async function api(path, data) {
  const response = await fetch(path, data ? {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  } : {});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "El servidor no pudo completar el cálculo.");
  return result;
}

function currentScenario() {
  return state.config.escenarios.find(item => item.clave === scenarioSelect.value);
}

function scenarioName(scenario) {
  if (scenario.estacionario) return "Demanda constante · Webster";
  return "Demanda variable · " + scenario.descarga;
}

function createDemandRows(scenario) {
  $("demand").replaceChildren();
  for (const [start, end, ...rates] of scenario.tramos) {
    const row = $("demand").insertRow();
    const period = clock(start * 3600, true) + "–" + clock(end * 3600, true);
    row.insertCell().textContent = period;
    for (const [index, rate] of rates.entries()) {
      const input = document.createElement("input");
      input.type = "number";
      input.min = "0";
      input.max = "3600";
      input.step = "0.1";
      input.required = true;
      input.value = rate;
      input.setAttribute("aria-label", period + ", demanda vía " + (index + 1) + " en vehículos por hora");
      row.insertCell().append(input);
    }
  }
}

function greenValues() {
  const lost = $("lost").valueAsNumber;
  for (const key of ["a", "b"]) {
    const green2 = $("cycle-" + key).valueAsNumber - lost - $("green-" + key).valueAsNumber;
    const output = $("green2-" + key);
    const minimum = currentScenario().minimos[1];
    const invalid = Number.isFinite(green2) && green2 < minimum - 1e-9;
    output.textContent = Number.isFinite(green2) ? number(green2, 1) + " s" : "—";
    if (invalid) output.textContent += " · mínimo " + minimum + " s";
    output.classList.toggle("invalid", invalid);
    $("green-" + key).setCustomValidity(invalid ? "Reduce este verde para dejar al menos " + minimum + " s a la vía 2." : "");
  }
}

function loadExample() {
  const scenario = state.config.escenarios[0];
  scenarioSelect.value = scenario.clave;
  $("lost").value = scenario.perdido;
  $("seed").value = state.config.semilla;
  state.config.politicas.forEach(([cycle, green], index) => {
    const key = ["a", "b"][index];
    $("cycle-" + key).value = cycle;
    $("green-" + key).value = green;
  });
  createDemandRows(scenario);
  configForm.querySelector("details").open = false;
  greenValues();
}

function formData() {
  const rates = [...$("demand").rows].map(row => [...row.querySelectorAll("input")].map(input => input.valueAsNumber));
  return {
    escenario: scenarioSelect.value, perdido: $("lost").valueAsNumber, semilla: $("seed").valueAsNumber,
    tasas: rates,
    politicas: ["a", "b"].map(key => [$("cycle-" + key).valueAsNumber, $("green-" + key).valueAsNumber]),
  };
}

function currentEvents() {
  return state.run.politicas[state.plan].eventos;
}

function pause() {
  state.playing = false;
  cancelAnimationFrame(state.frame);
  $("play").textContent = "Reproducir";
}

function go(time, exactIndex) {
  if (!state.run) return;
  state.time = Math.max(0, Math.min(time, state.run.horizonte));
  state.index = exactIndex ?? lastEvent(currentEvents(), state.time);
  drawRun(!state.playing);
}

function step() {
  pause();
  const events = currentEvents();
  const index = Math.min(events.length - 1, state.index + 1);
  go(events[index][0], index);
}

function animate(now) {
  if (!state.playing) return;
  const elapsed = Math.min(now - state.lastFrame, 250) / 1000;
  state.lastFrame = now;
  go(state.time + elapsed * Number($("speed").value));
  if (state.time >= state.run.horizonte) pause();
  else state.frame = requestAnimationFrame(animate);
}

function selectPlan(plan) {
  state.plan = plan;
  state.queuePlot = null;
  policyButtons.forEach((button, index) => button.setAttribute("aria-pressed", String(index === plan)));
  go(state.time);
}

function drawRun(forcePlot = false) {
  if (!state.run || state.tab !== 0) return;
  const events = currentEvents();
  const event = events[state.index];
  const [at, type, lane, phase, q1, q2, served1, served2, phaseEnd] = event;
  const finished = type === "fin";
  const greenLane = phase === 0 ? 1 : phase === 2 ? 2 : 0;
  $("clock").textContent = clock(state.time);
  $("phase").textContent = finished ? "Jornada finalizada" : greenLane ? "Vía " + greenLane + " en verde" : "Ambas en rojo";
  $("phase-dot").dataset.phase = finished ? "" : greenLane ? "green" : "red";
  $("phase-left").textContent = finished ? "" : "Quedan " + number(Math.ceil(Math.max(0, phaseEnd - state.time) * 10) / 10, 1) + " s";
  $("queue-a").textContent = number(q1);
  $("queue-b").textContent = number(q2);
  $("served").textContent = number(served1 + served2);
  $("time").value = Math.round(state.time);
  $("time").setAttribute("aria-valuetext", clock(state.time));
  $("step").disabled = finished;
  const types = { inicio: "Inicio", fin: "Fin de la jornada", fase: "Cambio de fase", llegada: "Llegada", salida: "Salida de la cola", paso: "Paso directo" };
  $("event").textContent = types[type] + (lane ? " · vía " + lane : "") + " · " + eventClock(at);
  const arrivals = state.run.politicas[state.plan].llegadasPorVia;
  drawIntersection($("intersection"), events, state.index, arrivals, state.time);

  const span = 600;
  const endOfDay = state.run.horizonte;
  const start = Math.floor(Math.min(state.time, endOfDay - 1) / span) * span;
  const end = Math.min(start + span, endOfDay);
  if (state.queuePlot?.start !== start) {
    state.queuePlot = {
      start, end, cursor: null,
      sets: [
        { points: queueSeries(events, 1, start, end), color: colors.via1 },
        { points: queueSeries(events, 2, start, end), color: colors.via2 },
      ],
    };
    $("queue-context").textContent = clock(start, true) + "–" + clock(end, true) + " · Plan " + ["A", "B"][state.plan] + " · vehículos en espera";
    $("run-delay").textContent = "Demora de la réplica completa " + number(state.run.politicas[state.plan].demora, 2) + " vehículo-minutos.";
  }
  const plot = state.queuePlot;
  const cursor = Math.floor(state.time / 1.5) * 1.5;
  if (forcePlot || cursor !== plot.cursor) {
    plot.cursor = cursor;
    drawPlot($("queue-plot"), plot.sets, { range: [plot.start, plot.end], label: value => clock(value, true), step: true, cursor: state.time });
  }
}

function setRunControls(enabled) {
  for (const element of [...policyButtons, ...jumpButtons, $("play"), $("restart"), $("step"), $("time")]) {
    element.disabled = !enabled;
  }
}

function lockForm(locked) {
  for (const element of configForm.querySelectorAll("input, select, button")) element.disabled = locked;
}

async function simulate(restore = false) {
  const data = formData();
  pause();
  state.simulating = true;
  lockForm(true);
  status($("form-status"), "Calculando la réplica de ambos planes…");
  try {
    const run = await api("/api/simular", data);
    for (const policy of run.politicas) policy.llegadasPorVia = indexArrivals(policy.eventos);
    state.run = run;
    state.applied = data;
    state.comparison = null;
    state.comparing = false;
    state.estimatingDefault = restore;
    state.queuePlot = null;
    $("time").max = run.horizonte;
    $("estimate").disabled = false;
    $("replicas").disabled = false;
    setRunControls(true);
    const scenario = currentScenario();
    $("run-context").textContent = scenarioName(scenario) + " · Réplica 1";
    $("compare-context").textContent = scenarioName(scenario) + " · Semilla " + data.semilla + " · Llegadas comunes";
    if (restore) {
      $("speed").value = "5";
      $("replicas").value = "100";
      state.time = 61200;
      selectPlan(0);
    } else go(state.time);
    status($("form-status"), "Réplica lista para reproducir.");
    status($("compare-status"), "Calcula la estimación de Monte Carlo para los planes aplicados.");
    drawMetrics();
    if (state.tab === 1) showComparison();
  } catch (error) {
    status($("form-status"), error.message + (state.run ? " Sigue disponible la corrida anterior." : ""), true);
  } finally {
    state.simulating = false;
    lockForm(false);
  }
}

function drawMetrics() {
  const body = $("metrics");
  body.replaceChildren();
  if (!state.applied) return;
  const metrics = state.comparison?.politicas;
  const format = (value, digits) => Number.isFinite(value) ? number(value, digits) : "—";
  const rows = [
    ["Ciclo · C (s)", (_metric, [cycle]) => format(cycle, 1)],
    ["Verde vía 1 · g₁ (s)", (_metric, [, green]) => format(green, 1)],
    ["Verde vía 2 · g₂ (s)", (_metric, [cycle, green]) => format(cycle - state.applied.perdido - green, 1)],
    ["Demora diaria media (vehículo-minutos)", metric => format(metric?.demora, 2)],
    ["IC del 95 % de la demora diaria", metric => metric ? metric.ic95.map(value => format(value, 2)).join(" – ") : "—"],
    ["Espera media vía 1 (s/vehículo)", metric => format(metric?.esperas[0], 2)],
    ["Espera media vía 2 (s/vehículo)", metric => format(metric?.esperas[1], 2)],
    ["Vehículos atendidos por día", metric => format(metric?.atendidos, 1)],
    ["Llegadas por día", metric => format(metric?.llegadas, 1)],
  ];
  for (const [label, value] of rows) {
    const row = body.insertRow();
    const heading = document.createElement("th");
    heading.scope = "row";
    heading.textContent = label;
    row.append(heading);
    for (const [index, policy] of state.applied.politicas.entries()) {
      row.insertCell().textContent = value(metrics?.[index], policy);
    }
  }
}

async function estimate() {
  const data = state.applied;
  if (!data || state.comparing) return;
  const replicas = Number($("replicas").value);
  state.comparing = true;
  state.estimatingDefault = false;
  $("estimate").disabled = true;
  $("replicas").disabled = true;
  status($("compare-status"), "Calculando " + replicas + " réplicas por plan…");
  try {
    const result = await api("/api/comparar", { ...data, replicas });
    if (state.applied !== data) return;
    state.comparison = result;
    drawMetrics();
    const [a, b] = result.politicas;
    const change = a.demora > 0 ? (b.demora - a.demora) / a.demora * 100 : null;
    let summary = result.replicas + " réplicas por plan.";
    if (change !== null) {
      summary += " Cambio de B frente a A en demora diaria media " + (change >= 0 ? "+" : "−") + number(Math.abs(change), 1) + " %.";
    }
    status($("compare-status"), summary);
  } catch (error) {
    if (state.applied === data) {
      status($("compare-status"), error.message + (state.comparison ? " Se muestran los resultados anteriores." : ""), true);
    }
  } finally {
    if (state.applied === data) {
      state.comparing = false;
      $("estimate").disabled = false;
      $("replicas").disabled = false;
    }
  }
}

function drawComparison() {
  if (!state.run || state.tab !== 1) return;
  const ranges = { morning: [25200, 32400], evening: [61200, 68400], day: [0, state.run.horizonte] };
  const range = ranges[$("compare-range").value];
  const lane = Number($("compare-lane").value);
  const sets = state.run.politicas.map(({ eventos }, index) => ({
    points: queueSeries(eventos, lane, ...range),
    color: index === 0 ? colors.a : colors.b,
  }));
  drawPlot($("compare-plot"), sets, { range, label: value => clock(value, true), step: true });
  const scenario = state.config.escenarios.find(item => item.clave === state.applied.escenario);
  const rateIndex = scenario.tramos.findIndex(([start, end]) => start * 3600 <= range[0] && range[0] < end * 3600);
  const fullDay = $("compare-range").value === "day";
  const rates = state.applied.tasas;
  const rate = fullDay ? Math.max(...rates.map(pair => pair[lane - 1])) : rates[rateIndex][lane - 1];
  const capacity = state.applied.politicas.map(([cycle, green]) => {
    const laneGreen = lane === 1 ? green : cycle - state.applied.perdido - green;
    return scenario.saturacion * laneGreen / cycle;
  });
  $("capacity").textContent = "Vía " + lane + " · " + (fullDay ? "Demanda máxima " : "Demanda al inicio del tramo ")
    + number(rate, 1) + " veh/h · Capacidad estimada s × g/C: plan A "
    + number(capacity[0], 1) + " veh/h, plan B " + number(capacity[1], 1) + " veh/h.";
}

function drawReference() {
  if (state.tab !== 1 || !state.reference?.puntos.length) return;
  const { puntos } = state.reference;
  drawPlot($("webster-plot"), [
    { points: puntos.map(([cycle, analytical]) => [cycle, analytical]), color: colors.a },
    { points: puntos.map(([cycle, , simulated]) => [cycle, simulated]), color: colors.b },
  ], { range: [puntos[0][0], puntos.at(-1)[0]], label: value => number(value, 1) + " s" });
}

async function showReference() {
  try {
    state.reference = await api("/api/webster");
    const { q: [q1, q2], s, perdido, y, ciclo, verdes, demora, puntos } = state.reference;
    const inputs = [
      ["Demanda q₁ y q₂", number(q1) + " / " + number(q2) + " veh/h"],
      ["Saturación s₁ = s₂", number(s) + " veh/h"],
      ["Tiempo perdido L", number(perdido) + " s"],
    ];
    for (const [key, value] of inputs) {
      const term = document.createElement("dt");
      const description = document.createElement("dd");
      term.textContent = key;
      description.textContent = value;
      $("webster-inputs").append(term, description);
    }
    $("webster-y").textContent = "Y = " + number(q1) + "/" + number(s) + " + " + number(q2) + "/" + number(s) + " = " + number(y, 3);
    $("webster-c").textContent = "Cw ≈ " + number(ciclo, 2) + " s · Verdes de " + verdes.map(value => number(value, 2)).join(" y ") + " s";
    const match = puntos.find(([point]) => Math.abs(point - ciclo) < .01);
    const desc = "A ese ciclo, Webster estima " + number(demora, 3) + " s/vehículo.";
    $("webster-result").textContent = match ? desc + " La corrida guardada da " + number(match[2], 3) + " s/vehículo." : desc;
    if (!puntos.length) $("webster-note").textContent = "Genera el CSV de calibración desde la consola para ver la curva.";
    $("webster-plot").hidden = !puntos.length;
    drawReference();
  } catch (error) {
    $("webster-result").textContent = error.message;
    $("webster-plot").hidden = true;
  }
}

function showComparison() {
  drawComparison();
  drawReference();
  if (state.run && state.estimatingDefault) estimate();
}

function openTab(index) {
  state.tab = index;
  tabs.forEach((tab, tabIndex) => {
    const selected = tabIndex === index;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    $(tab.getAttribute("aria-controls")).hidden = !selected;
  });
  if (index === 0) drawRun(true);
  else {
    pause();
    if (index === 1) showComparison();
  }
}

configForm.addEventListener("input", () => {
  if (state.config && !state.simulating) {
    greenValues();
    status($("form-status"), "Aplica los cambios para recalcular la corrida.");
  }
});
scenarioSelect.addEventListener("change", () => {
  createDemandRows(currentScenario());
  greenValues();
});
configForm.addEventListener("submit", event => {
  event.preventDefault();
  if (state.config && !state.simulating) simulate();
});
configForm.addEventListener("invalid", event => {
  const panel = event.target.closest("details");
  if (panel) panel.open = true;
}, true);
$("restore").addEventListener("click", () => {
  loadExample();
  simulate(true);
});
policyButtons.forEach((button, index) => button.addEventListener("click", () => selectPlan(index)));
$("play").addEventListener("click", () => {
  if (state.playing) {
    pause();
    return;
  }
  if (state.time >= state.run.horizonte) go(0, 0);
  state.playing = true;
  $("play").textContent = "Pausar";
  state.lastFrame = performance.now();
  state.frame = requestAnimationFrame(animate);
});
$("restart").addEventListener("click", () => { pause(); go(0, 0); });
$("step").addEventListener("click", step);
$("time").addEventListener("input", event => { pause(); go(Number(event.target.value)); });
jumpButtons.forEach(button => button.addEventListener("click", () => { pause(); go(Number(button.dataset.jump)); }));
document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
tabs.forEach((tab, index) => tab.addEventListener("click", () => openTab(index)));
for (const tab of tabs) {
  tab.addEventListener("keydown", event => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const index = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1
      : (state.tab + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
    openTab(index);
    tabs[index].focus();
  });
}
$("estimate-form").addEventListener("submit", event => { event.preventDefault(); estimate(); });
$("compare-lane").addEventListener("change", drawComparison);
$("compare-range").addEventListener("change", drawComparison);
window.addEventListener("resize", () => {
  if (state.tab === 0) drawRun(true);
  else { drawComparison(); drawReference(); }
});

async function start() {
  setRunControls(false);
  try {
    state.config = await api("/api/config");
    scenarioSelect.replaceChildren(...state.config.escenarios.map(scenario => new Option(scenarioName(scenario), scenario.clave)));
    $("seed").max = state.config.semilla_max;
    loadExample();
    showReference();
    await simulate(true);
  } catch (error) {
    status($("form-status"), "No se pudo iniciar la vista. " + error.message, true);
  }
}

initVariables();
start();
