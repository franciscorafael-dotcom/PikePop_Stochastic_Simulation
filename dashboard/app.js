const API = "/api/v1";
const svgNamespace = "http://www.w3.org/2000/svg";
let activeMode = "baseline";

const byId = (id) => document.getElementById(id);

function setMode(mode) {
  activeMode = mode;
  document.body.classList.toggle("managed-mode", mode === "managed");
  byId("baseline-tab").classList.toggle("active", mode === "baseline");
  byId("managed-tab").classList.toggle("active", mode === "managed");
  byId("baseline-tab").setAttribute("aria-selected", String(mode === "baseline"));
  byId("managed-tab").setAttribute("aria-selected", String(mode === "managed"));
  byId("result-title").textContent = mode === "baseline"
    ? "A população ao longo do tempo"
    : "População total e perfil tímido";
  byId("run-status").textContent = mode === "baseline"
    ? "Sem captura seletiva; ambiente médio constante."
    : "A captura começa no ano selecionado; ambiente sorteado da série escolhida.";
}

function svgElement(name, attributes = {}, text = "") {
  const element = document.createElementNS(svgNamespace, name);
  Object.entries(attributes).forEach(([key, value]) => element.setAttribute(key, value));
  if (text) element.textContent = text;
  return element;
}

function drawChart(totalSeries, shySeries = null) {
  const chart = byId("population-chart");
  chart.replaceChildren();
  const width = 900;
  const height = 360;
  const margin = { top: 22, right: 20, bottom: 43, left: 58 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const length = totalSeries.mean.length;
  if (!length) return;

  const maxValue = Math.max(1, ...totalSeries.upper_95, ...(shySeries?.upper_95 || []));
  const yMaximum = Math.ceil(maxValue / 100) * 100 || 100;
  const x = (index) => margin.left + (length === 1 ? plotWidth / 2 : index * plotWidth / (length - 1));
  const y = (value) => margin.top + plotHeight - (value / yMaximum) * plotHeight;

  for (let tick = 0; tick <= 4; tick += 1) {
    const value = yMaximum * tick / 4;
    const tickY = y(value);
    chart.append(svgElement("line", { x1: margin.left, y1: tickY, x2: width - margin.right,
      y2: tickY, class: "grid-line" }));
    chart.append(svgElement("text", { x: margin.left - 10, y: tickY + 4,
      "text-anchor": "end", class: "axis-label" }, String(Math.round(value))));
  }

  [0, Math.floor((length - 1) / 2), length - 1].forEach((index) => {
    chart.append(svgElement("text", { x: x(index), y: height - 13, "text-anchor": "middle",
      class: "axis-label" }, `Ano ${index}`));
  });

  const areaPoints = totalSeries.upper_95.map((value, index) => `${x(index)},${y(value)}`)
    .concat(totalSeries.lower_95.slice().reverse()
      .map((value, index) => `${x(length - 1 - index)},${y(value)}`));
  chart.append(svgElement("polygon", { points: areaPoints.join(" "), class: "ci-area" }));

  const addLine = (series, lineClass, dotClass) => {
    const points = series.mean.map((value, index) => `${index === 0 ? "M" : "L"}${x(index)},${y(value)}`).join(" ");
    // pathLength="1" lets the CSS draw animation work for any line length.
    chart.append(svgElement("path", { d: points, class: lineClass, pathLength: 1 }));
    const last = series.mean.length - 1;
    chart.append(svgElement("circle", { cx: x(last), cy: y(series.mean[last]), r: 4.5, class: dotClass }));
  };
  addLine(totalSeries, "chart-line", "end-dot");
  if (shySeries) addLine(shySeries, "chart-line shy", "end-dot shy");
}

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const formatCount = (value) => Math.round(value).toLocaleString("pt-PT");
const formatPercent = (value) => `${value.toFixed(1)}%`;

function updateMetric(id, value) {
  const element = byId(id);
  cancelAnimationFrame(element._frame);
  element._value = undefined;
  element.textContent = value;
}

// Counts smoothly from the value currently shown to the new one.
function animateMetric(id, target, format) {
  const element = byId(id);
  const start = Number.isFinite(element._value) ? element._value : 0;
  element._value = target;
  cancelAnimationFrame(element._frame);
  if (reducedMotion.matches) {
    element.textContent = format(target);
    return;
  }
  const duration = 700;
  const startTime = performance.now();
  const step = (now) => {
    const progress = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    element.textContent = format(start + (target - start) * eased);
    if (progress < 1) element._frame = requestAnimationFrame(step);
  };
  element._frame = requestAnimationFrame(step);
}

function setStatus(text, isError = false) {
  const status = byId("run-status");
  status.textContent = text;
  status.classList.toggle("error", isError);
  status.classList.remove("flash");
  void status.offsetWidth; // restart the fade animation
  status.classList.add("flash");
}

function renderBaseline(result) {
  drawChart(result.population);
  const finalIndex = result.population.mean.length - 1;
  animateMetric("final-pop", result.population.mean[finalIndex], formatCount);
  updateMetric("final-shy", "—");
  updateMetric("extinction", "—");
  setStatus(`${result.num_trials} ensaios · ${result.num_steps} anos · intervalo de confiança aproximado a 95%.`);
}

function renderManaged(result) {
  drawChart(result.population, result.shy_population);
  const finalIndex = result.population.mean.length - 1;
  animateMetric("final-pop", result.population.mean[finalIndex], formatCount);
  animateMetric("final-shy", result.shy_population.mean[finalIndex], formatCount);
  animateMetric("extinction", result.extinction_probability * 100, formatPercent);
  const scenarioNames = { all: "todos os anos", favourable: "anos favoráveis", unfavourable: "anos desfavoráveis" };
  setStatus(`${result.num_trials} ensaios · ${result.num_steps} anos · ${scenarioNames[result.scenario]} · IC de extinção (Wilson, 95%): ${(result.extinction_ci95_lower * 100).toFixed(1)}%–${(result.extinction_ci95_upper * 100).toFixed(1)}%`);
}

async function executeSimulation(event) {
  event?.preventDefault();
  const button = byId("run-button");
  const resultsPanel = document.querySelector(".results-panel");
  button.disabled = true;
  button.classList.add("is-loading");
  resultsPanel.classList.add("is-loading");
  button.querySelector("span:first-child").textContent = "A simular";
  setStatus("A executar ensaios estocásticos…");

  const common = {
    num_trials: Number(byId("trials").value),
    num_steps: Number(byId("steps").value),
    birth_prob: Number(byId("birth").value),
    death_prob: Number(byId("death").value),
    max_pop: 1000,
    initial_pop: 100,
  };
  let endpoint = "/simulations/baseline";
  let payload = common;
  if (activeMode === "managed") {
    endpoint = "/simulations/managed";
    payload = {
      ...common,
      scenario: byId("scenario").value,
      control_step: Number(byId("control-step").value),
      capture_prob_active: Number(byId("capture").value),
      drawdown_factor: Number(byId("drawdown").value),
    };
  }

  try {
    const response = await fetch(`${API}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || `Pedido falhou (${response.status}).`);
    if (activeMode === "baseline") renderBaseline(result);
    else renderManaged(result);
  } catch (error) {
    setStatus(`Não foi possível executar: ${error.message}`, true);
  } finally {
    button.disabled = false;
    button.classList.remove("is-loading");
    resultsPanel.classList.remove("is-loading");
    button.querySelector("span:first-child").textContent = "Executar simulação";
  }
}

async function loadEnvironment() {
  try {
    const response = await fetch(`${API}/environment`);
    if (!response.ok) throw new Error("Não foi possível carregar a série ambiental.");
    const data = await response.json();
    const changes = data.observations.map((item) => item.spring_change_pct_points);
    byId("years-count").textContent = String(data.observations.length);
    byId("spring-range").textContent = changes.length
      ? `${Math.min(...changes).toFixed(1)} a ${Math.max(...changes).toFixed(1)} p.p.` : "—";
    const firstYear = data.observations[0]?.year;
    const lastYear = data.observations[data.observations.length - 1]?.year;
    byId("data-note").textContent = firstYear && lastYear
      ? `Variação março–maio · ${firstYear}–${lastYear}` : "Sem anos completos na série.";
  } catch (error) {
    byId("data-note").textContent = error.message;
  }
}

byId("baseline-tab").addEventListener("click", () => setMode("baseline"));
byId("managed-tab").addEventListener("click", () => setMode("managed"));
byId("simulation-form").addEventListener("submit", executeSimulation);
byId("theme-toggle").addEventListener("click", () => {
  const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = nextTheme;
  localStorage.setItem("azibo-theme", nextTheme);
  byId("theme-icon").textContent = nextTheme === "dark" ? "☀" : "☾";
  byId("theme-toggle").setAttribute("aria-label", nextTheme === "dark"
    ? "Ativar modo claro" : "Ativar modo escuro");
});
[["trials", "trials-output"], ["steps", "steps-output"]].forEach(([inputId, outputId]) => {
  byId(inputId).addEventListener("input", () => { byId(outputId).value = byId(inputId).value; });
});

const savedTheme = localStorage.getItem("azibo-theme");
const preferredDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
const initialTheme = savedTheme || (preferredDark ? "dark" : "light");
document.documentElement.dataset.theme = initialTheme;
byId("theme-icon").textContent = initialTheme === "dark" ? "☀" : "☾";
byId("theme-toggle").setAttribute("aria-label", initialTheme === "dark"
  ? "Ativar modo claro" : "Ativar modo escuro");

loadEnvironment().then(() => executeSimulation());
