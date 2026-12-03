const API = "/api/v1";
const svgNamespace = "http://www.w3.org/2000/svg";
let activeMode = "baseline";
let lastResult = null;
let lastEnvironment = null;
let envError = false;

const TRANSLATIONS = {
  pt: {
    htmlLang: "pt",
    locale: "pt-PT",
    pageTitle: "Azibo — Dinâmica do Lúcio",
    brandAria: "Azibo, início",
    themeTitle: "Alternar tema",
    themeToDark: "Ativar modo escuro",
    themeToLight: "Ativar modo claro",
    langButton: "EN",
    langAria: "Switch to English",
    heroTitle: "O futuro da<br><em>população de lúcios.</em>",
    heroIntro: "Um pequeno laboratório para explorar a vida do lúcio nas águas tranquilas do Azibo.",
    heroLink: "Explorar simulações",
    heroAlt: "Lúcio a saltar da água",
    stripAria: "Resumo dos dados ambientais",
    yearsLabel: "Anos com dados",
    springLabel: "Variação na primavera",
    placeLabel: "Local",
    placeValue: "Albufeira do Azibo",
    dataLoading: "A carregar a série ambiental…",
    dataNote: (first, last) => `Variação março–maio · ${first}–${last}`,
    dataEmpty: "Sem anos completos na série.",
    dataError: "Não foi possível carregar a série ambiental.",
    rangeJoin: "a",
    guideSummary: "Como funciona este modelo?",
    guide1: "<h3>O que significa um ano?</h3><p>Cada passo da simulação representa um ano. O primeiro ponto é a população inicial; os seguintes mostram a população depois de cada atualização.</p>",
    guide2: "<h3>Como entram os dados do Azibo?</h3><p>Para cada ano completo, calculamos a diferença entre o volume armazenado em maio e em março. O modelo sorteia um desses valores históricos, com reposição, em cada ano simulado. Por isso, uma simulação de 120 anos pode reutilizar condições observadas.</p>",
    guide3: "<h3>Porque faltam alguns anos?</h3><p>1989 não tem registos de março nem maio. 2023 tem março, mas não maio. Sem os dois meses não é possível calcular a variação primaveril, por isso esses anos não entram no índice ambiental.</p>",
    guide4: "<h3>O que acontece aos peixes?</h3><p>Em cada ano aplicam-se mortalidade natural e, quando ativa, captura seletiva. Os sobreviventes envelhecem e podem gerar recrutas; a reprodução depende da densidade, do ambiente e do perfil comportamental.</p>",
    guide5: "<h3>Como ler o gráfico?</h3><p>A linha mostra a média entre ensaios independentes. A faixa mostra o intervalo de confiança aproximado a 95%. Uma simulação é uma exploração do modelo, não um censo nem uma previsão da população real.</p>",
    guide6: "<h3>O que muda com a captura?</h3><p>Os peixes ativos e tímidos têm probabilidades de captura diferentes. O plano começa no ano escolhido; o fator de descida da água altera o recrutamento a partir desse mesmo ano.</p><p><strong>Nota:</strong> se o “Início da captura” for 0, a captura nunca chega a ser ativada, ou seja, é como se não houvesse captura. O fator de descida da água continua a aplicar-se desde o primeiro ano.</p>",
    explorerTitle: "Vamos experimentar?",
    modeAria: "Tipo de simulação",
    modeBaseline: "Natural",
    modeManaged: "Com captura",
    scenarioLabel: "Condições ambientais",
    scenarioAll: "Todos os anos observados",
    scenarioFav: "Primaveras favoráveis",
    scenarioUnfav: "Primaveras desfavoráveis",
    trialsLabel: "Ensaios",
    stepsLabel: "Anos simulados",
    birthLabel: "Recrutamento",
    deathLabel: "Mortalidade",
    controlLabel: "Início da captura",
    captureLabel: "Captura ativa",
    drawdownLabel: "Fator de descida da água",
    runButton: "Executar simulação",
    running: "A simular",
    runningStatus: "A executar ensaios estocásticos…",
    unitLabel: "Média e intervalo de confiança",
    chartAria: "Gráfico da população ao longo dos anos",
    legendTotal: "População total",
    legendShy: "Perfil tímido",
    legendCI: "Intervalo de confiança",
    metricFinal: "População final média",
    metricFinalSub: "indivíduos no último ano",
    metricShy: "Perfil tímido",
    metricShySub: "média no último ano",
    metricExt: "Probabilidade de extinção",
    metricExtSub: "estimada nos ensaios",
    titleBaseline: "A população ao longo do tempo",
    titleManaged: "População total e perfil tímido",
    hintBaseline: "Sem captura seletiva; ambiente médio constante.",
    hintManaged: "A captura começa no ano selecionado; ambiente sorteado da série escolhida.",
    axisYear: "Ano",
    trials: "ensaios",
    years: "anos",
    ciNote: "intervalo de confiança aproximado a 95%.",
    scenarioNames: { all: "todos os anos", favourable: "anos favoráveis", unfavourable: "anos desfavoráveis" },
    extinctionCI: "IC de extinção (Wilson, 95%)",
    requestFailed: (status) => `Pedido falhou (${status}).`,
    runError: "Não foi possível executar",
  },
  en: {
    htmlLang: "en",
    locale: "en-GB",
    pageTitle: "Azibo — Pike Dynamics",
    brandAria: "Azibo, home",
    themeTitle: "Toggle theme",
    themeToDark: "Switch to dark mode",
    themeToLight: "Switch to light mode",
    langButton: "PT",
    langAria: "Mudar para português",
    heroTitle: "The future of the<br><em>pike population.</em>",
    heroIntro: "A small laboratory for exploring the life of the pike in the calm waters of Azibo.",
    heroLink: "Explore simulations",
    heroAlt: "Pike leaping out of the water",
    stripAria: "Environmental data summary",
    yearsLabel: "Years with data",
    springLabel: "Spring change",
    placeLabel: "Location",
    placeValue: "Azibo Reservoir",
    dataLoading: "Loading the environmental series…",
    dataNote: (first, last) => `March–May change · ${first}–${last}`,
    dataEmpty: "No complete years in the series.",
    dataError: "Could not load the environmental series.",
    rangeJoin: "to",
    guideSummary: "How does this model work?",
    guide1: "<h3>What does a year mean?</h3><p>Each simulation step represents one year. The first point is the initial population; the following ones show the population after each update.</p>",
    guide2: "<h3>How do the Azibo data come in?</h3><p>For each complete year, we compute the difference between the stored volume in May and in March. The model draws one of these historical values, with replacement, for each simulated year. That is why a 120-year simulation may reuse observed conditions.</p>",
    guide3: "<h3>Why are some years missing?</h3><p>1989 has no March or May records. 2023 has March but not May. Without both months the spring change cannot be computed, so those years are left out of the environmental index.</p>",
    guide4: "<h3>What happens to the fish?</h3><p>Each year, natural mortality is applied and, when active, selective capture. Survivors age and may produce recruits; reproduction depends on density, the environment and the behavioural profile.</p>",
    guide5: "<h3>How to read the chart?</h3><p>The line shows the mean across independent trials. The band shows the approximate 95% confidence interval. A simulation is an exploration of the model, not a census or a forecast of the real population.</p>",
    guide6: "<h3>What changes with capture?</h3><p>Active and shy fish have different capture probabilities. The plan starts in the chosen year; the water drawdown factor changes recruitment from that same year onwards.</p><p><strong>Note:</strong> if “Capture start” is 0, capture is never activated, i.e. it is as if there were no capture. The water drawdown factor still applies from the first year.</p>",
    explorerTitle: "Shall we experiment?",
    modeAria: "Simulation type",
    modeBaseline: "Natural",
    modeManaged: "With capture",
    scenarioLabel: "Environmental conditions",
    scenarioAll: "All observed years",
    scenarioFav: "Favourable springs",
    scenarioUnfav: "Unfavourable springs",
    trialsLabel: "Trials",
    stepsLabel: "Simulated years",
    birthLabel: "Recruitment",
    deathLabel: "Mortality",
    controlLabel: "Capture start",
    captureLabel: "Active capture",
    drawdownLabel: "Water drawdown factor",
    runButton: "Run simulation",
    running: "Simulating",
    runningStatus: "Running stochastic trials…",
    unitLabel: "Mean and confidence interval",
    chartAria: "Chart of the population over the years",
    legendTotal: "Total population",
    legendShy: "Shy profile",
    legendCI: "Confidence interval",
    metricFinal: "Mean final population",
    metricFinalSub: "individuals in the last year",
    metricShy: "Shy profile",
    metricShySub: "mean in the last year",
    metricExt: "Extinction probability",
    metricExtSub: "estimated over the trials",
    titleBaseline: "The population over time",
    titleManaged: "Total population and shy profile",
    hintBaseline: "No selective capture; constant average environment.",
    hintManaged: "Capture starts in the selected year; environment drawn from the chosen series.",
    axisYear: "Year",
    trials: "trials",
    years: "years",
    ciNote: "approximate 95% confidence interval.",
    scenarioNames: { all: "all years", favourable: "favourable years", unfavourable: "unfavourable years" },
    extinctionCI: "Extinction CI (Wilson, 95%)",
    requestFailed: (status) => `Request failed (${status}).`,
    runError: "Could not run",
  },
};

const savedLanguage = localStorage.getItem("azibo-lang");
let currentLang = savedLanguage in TRANSLATIONS ? savedLanguage
  : (navigator.language || "pt").toLowerCase().startsWith("pt") ? "pt" : "en";
const t = (key) => TRANSLATIONS[currentLang][key];

const byId = (id) => document.getElementById(id);

function setMode(mode) {
  activeMode = mode;
  document.body.classList.toggle("managed-mode", mode === "managed");
  byId("baseline-tab").classList.toggle("active", mode === "baseline");
  byId("managed-tab").classList.toggle("active", mode === "managed");
  byId("baseline-tab").setAttribute("aria-selected", String(mode === "baseline"));
  byId("managed-tab").setAttribute("aria-selected", String(mode === "managed"));
  lastResult = null;
  byId("result-title").textContent = t(mode === "baseline" ? "titleBaseline" : "titleManaged");
  byId("run-status").textContent = t(mode === "baseline" ? "hintBaseline" : "hintManaged");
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
      class: "axis-label" }, `${t("axisYear")} ${index}`));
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
const formatCount = (value) => Math.round(value).toLocaleString(t("locale"));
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
  setStatus(`${result.num_trials} ${t("trials")} · ${result.num_steps} ${t("years")} · ${t("ciNote")}`);
}

function renderManaged(result) {
  drawChart(result.population, result.shy_population);
  const finalIndex = result.population.mean.length - 1;
  animateMetric("final-pop", result.population.mean[finalIndex], formatCount);
  animateMetric("final-shy", result.shy_population.mean[finalIndex], formatCount);
  animateMetric("extinction", result.extinction_probability * 100, formatPercent);
  setStatus(`${result.num_trials} ${t("trials")} · ${result.num_steps} ${t("years")} · ${t("scenarioNames")[result.scenario]} · ${t("extinctionCI")}: ${(result.extinction_ci95_lower * 100).toFixed(1)}%–${(result.extinction_ci95_upper * 100).toFixed(1)}%`);
}

async function executeSimulation(event) {
  event?.preventDefault();
  const button = byId("run-button");
  const resultsPanel = document.querySelector(".results-panel");
  button.disabled = true;
  button.classList.add("is-loading");
  resultsPanel.classList.add("is-loading");
  button.querySelector("span:first-child").textContent = t("running");
  setStatus(t("runningStatus"));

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
    if (!response.ok) throw new Error(result.detail || t("requestFailed")(response.status));
    lastResult = { mode: activeMode, data: result };
    if (activeMode === "baseline") renderBaseline(result);
    else renderManaged(result);
  } catch (error) {
    lastResult = null;
    setStatus(`${t("runError")}: ${error.message}`, true);
  } finally {
    button.disabled = false;
    button.classList.remove("is-loading");
    resultsPanel.classList.remove("is-loading");
    button.querySelector("span:first-child").textContent = t("runButton");
  }
}

function renderEnvironment() {
  if (envError) {
    byId("data-note").textContent = t("dataError");
    return;
  }
  if (!lastEnvironment) return;
  const observations = lastEnvironment.observations;
  const changes = observations.map((item) => item.spring_change_pct_points);
  byId("years-count").textContent = String(observations.length);
  byId("spring-range").textContent = changes.length
    ? `${Math.min(...changes).toFixed(1)} ${t("rangeJoin")} ${Math.max(...changes).toFixed(1)} p.p.` : "—";
  const firstYear = observations[0]?.year;
  const lastYear = observations[observations.length - 1]?.year;
  byId("data-note").textContent = firstYear && lastYear
    ? t("dataNote")(firstYear, lastYear) : t("dataEmpty");
}

async function loadEnvironment() {
  try {
    const response = await fetch(`${API}/environment`);
    if (!response.ok) throw new Error(t("dataError"));
    lastEnvironment = await response.json();
    envError = false;
  } catch (error) {
    envError = true;
  }
  renderEnvironment();
}

function updateThemeLabel() {
  const isDark = document.documentElement.dataset.theme === "dark";
  byId("theme-toggle").setAttribute("aria-label", t(isDark ? "themeToLight" : "themeToDark"));
}

// Fills every element marked with data-i18n* from the current language table.
function applyLanguage(lang) {
  currentLang = lang;
  document.documentElement.lang = t("htmlLang");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-aria]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.i18nAria)));
  document.querySelectorAll("[data-i18n-alt]").forEach((el) => el.setAttribute("alt", t(el.dataset.i18nAlt)));
  document.querySelectorAll("[data-i18n-title]").forEach((el) => el.setAttribute("title", t(el.dataset.i18nTitle)));
  byId("lang-label").textContent = t("langButton");
  byId("lang-toggle").setAttribute("aria-label", t("langAria"));
  updateThemeLabel();
  if (byId("run-button").disabled) {
    byId("run-button").querySelector("span:first-child").textContent = t("running");
  }

  const runResult = lastResult;
  setMode(activeMode);
  // Redraw the last result so the axis, metrics and status use the new language.
  if (runResult && runResult.mode === activeMode) {
    lastResult = runResult;
    if (runResult.mode === "baseline") renderBaseline(runResult.data);
    else renderManaged(runResult.data);
  }
  renderEnvironment();
  if (byId("run-button").disabled) setStatus(t("runningStatus"));
}

byId("baseline-tab").addEventListener("click", () => setMode("baseline"));
byId("managed-tab").addEventListener("click", () => setMode("managed"));
byId("simulation-form").addEventListener("submit", executeSimulation);
byId("theme-toggle").addEventListener("click", () => {
  const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = nextTheme;
  localStorage.setItem("azibo-theme", nextTheme);
  byId("theme-icon").textContent = nextTheme === "dark" ? "☀" : "☾";
  updateThemeLabel();
});
byId("lang-toggle").addEventListener("click", () => {
  const nextLang = currentLang === "pt" ? "en" : "pt";
  localStorage.setItem("azibo-lang", nextLang);
  applyLanguage(nextLang);
});
[["trials", "trials-output"], ["steps", "steps-output"]].forEach(([inputId, outputId]) => {
  byId(inputId).addEventListener("input", () => { byId(outputId).value = byId(inputId).value; });
});

const savedTheme = localStorage.getItem("azibo-theme");
const preferredDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
const initialTheme = savedTheme || (preferredDark ? "dark" : "light");
document.documentElement.dataset.theme = initialTheme;
byId("theme-icon").textContent = initialTheme === "dark" ? "☀" : "☾";
applyLanguage(currentLang);

loadEnvironment().then(() => executeSimulation());
