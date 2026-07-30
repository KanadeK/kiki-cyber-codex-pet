import { PetRuntime, STATES } from "./pet-runtime.mjs";

const canvas = document.querySelector("#pet-canvas");
const loading = document.querySelector("#loading-state");
const errorPanel = document.querySelector("#error-state");
const diagnostics = document.querySelector("#diagnostics");
const stateControls = document.querySelector("#state-controls");
const liveStatus = document.querySelector("#live-status");
const pauseButton = document.querySelector("#pause-button");
const themeButton = document.querySelector("#theme-button");
const scenarioList = document.querySelector("#scenario-list");
const scenarioStatus = document.querySelector("#scenario-status");

let scenarioToken = 0;
let paused = false;

function setDiagnostic(frame) {
  diagnostics.innerHTML = `
    <div><dt>State</dt><dd>${frame.state}</dd></div>
    <div><dt>Cell</dt><dd>row ${frame.row}, column ${frame.column}</dd></div>
    <div><dt>Direction</dt><dd>${
      frame.look ? `${frame.look.degrees}° clockwise` : "neutral"
    }</dd></div>
    <div><dt>Playback</dt><dd>${frame.paused ? "still" : "animated"}</dd></div>
  `;
}

const runtime = new PetRuntime({
  canvas,
  onFrame: setDiagnostic,
  onState(name, state) {
    stateControls
      .querySelectorAll("button")
      .forEach((button) =>
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.state === name),
        ),
      );
    liveStatus.textContent = `${state.label} animation selected`;
  },
  onError(error) {
    loading.hidden = true;
    canvas.hidden = true;
    errorPanel.hidden = false;
    errorPanel.querySelector("code").textContent = error.message;
  },
});

Object.entries(STATES).forEach(([name, state], index) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "state-button";
  button.dataset.state = name;
  button.innerHTML = `<span>${String(index + 1).padStart(2, "0")}</span>${state.label}`;
  button.setAttribute("aria-pressed", name === "idle" ? "true" : "false");
  button.addEventListener("click", () => {
    scenarioToken += 1;
    runtime.setState(name);
  });
  stateControls.append(button);
});

function canvasVector(event) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: event.clientX - (rect.left + rect.width / 2),
    y: event.clientY - (rect.top + rect.height / 2),
    deadzone: Math.min(rect.width, rect.height) * 0.08,
  };
}

canvas.addEventListener("pointermove", (event) => {
  const vector = canvasVector(event);
  runtime.setLookVector(vector.x, vector.y, vector.deadzone);
});
canvas.addEventListener("pointerleave", () => runtime.clearLook());
canvas.addEventListener("pointerdown", (event) => {
  canvas.setPointerCapture(event.pointerId);
  const vector = canvasVector(event);
  runtime.setLookVector(vector.x, vector.y, vector.deadzone);
});

const keyVectors = {
  ArrowUp: [0, -100],
  ArrowRight: [100, 0],
  ArrowDown: [0, 100],
  ArrowLeft: [-100, 0],
};
document.addEventListener("keydown", (event) => {
  if (event.key in keyVectors) {
    event.preventDefault();
    runtime.setLookVector(...keyVectors[event.key], 1);
    liveStatus.textContent = `${event.key.replace("Arrow", "")} look selected`;
  } else if (/^[1-9]$/.test(event.key)) {
    const name = Object.keys(STATES)[Number(event.key) - 1];
    runtime.setState(name);
  } else if (event.key === "Escape") {
    runtime.clearLook();
    liveStatus.textContent = "Neutral look restored";
  } else if (event.key === " ") {
    event.preventDefault();
    runtime.setState("waving");
  }
});

pauseButton.addEventListener("click", () => {
  paused = !paused;
  runtime.setPaused(paused);
  pauseButton.setAttribute("aria-pressed", String(paused));
  pauseButton.querySelector("span").textContent = paused ? "Resume" : "Pause";
  liveStatus.textContent = paused ? "Animation paused" : "Animation resumed";
});

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeButton.setAttribute("aria-pressed", String(theme === "dark"));
  themeButton.querySelector("span").textContent =
    theme === "dark" ? "Light mode" : "Dark mode";
}

const savedTheme = localStorage.getItem("kiki-pet-theme");
if (savedTheme === "light" || savedTheme === "dark") {
  applyTheme(savedTheme);
} else {
  applyTheme(
    matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light",
  );
}
themeButton.addEventListener("click", () => {
  const current =
    document.documentElement.dataset.theme ||
    (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const next = current === "dark" ? "light" : "dark";
  localStorage.setItem("kiki-pet-theme", next);
  applyTheme(next);
});

const wait = (duration) =>
  new Promise((resolve) => window.setTimeout(resolve, duration));

async function runScenario(scenario) {
  const token = ++scenarioToken;
  scenarioStatus.textContent = `Running ${scenario.name}`;
  for (const step of scenario.steps) {
    if (token !== scenarioToken) {
      return;
    }
    runtime.setState(step.state);
    if (step.look) {
      runtime.setLookVector(step.look[0], step.look[1], 1);
    }
    scenarioStatus.textContent = `${scenario.name}: ${step.caption}`;
    await wait(step.durationMs);
    runtime.clearLook();
  }
  if (token === scenarioToken) {
    runtime.setState("idle");
    scenarioStatus.textContent = `${scenario.name} complete`;
  }
}

async function loadScenarios() {
  try {
    const response = await fetch("./examples/scenarios.json");
    if (!response.ok) {
      throw new Error(`scenario request returned ${response.status}`);
    }
    const scenarios = await response.json();
    scenarioList.replaceChildren();
    scenarios.forEach((scenario) => {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML = `<strong>${scenario.name}</strong><span>${scenario.description}</span>`;
      button.addEventListener("click", () => runScenario(scenario));
      item.append(button);
      scenarioList.append(item);
    });
  } catch (error) {
    scenarioList.innerHTML = `<li class="scenario-error">Examples unavailable: ${error.message}</li>`;
  }
}

Promise.all([runtime.load("./pet/pet.json"), loadScenarios()])
  .then(([manifest]) => {
    loading.hidden = true;
    canvas.hidden = false;
    document.querySelector("#pet-name").textContent = manifest.displayName;
    document.querySelector("#pet-description").textContent = manifest.description;
    liveStatus.textContent = `${manifest.displayName} is ready`;
  })
  .catch(() => {
    // PetRuntime renders the actionable error state.
  });
