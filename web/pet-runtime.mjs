export const CELL_WIDTH = 192;
export const CELL_HEIGHT = 208;
export const ATLAS_COLUMNS = 8;
export const ATLAS_ROWS = 11;

export const STATES = Object.freeze({
  idle: {
    row: 0,
    durations: [280, 110, 110, 140, 140, 320],
    label: "Idle",
  },
  "running-right": {
    row: 1,
    durations: [120, 120, 120, 120, 120, 120, 120, 220],
    label: "Run right",
  },
  "running-left": {
    row: 2,
    durations: [120, 120, 120, 120, 120, 120, 120, 220],
    label: "Run left",
  },
  waving: {
    row: 3,
    durations: [140, 140, 140, 280],
    label: "Wave",
  },
  jumping: {
    row: 4,
    durations: [140, 140, 140, 140, 280],
    label: "Jump",
  },
  failed: {
    row: 5,
    durations: [140, 140, 140, 140, 140, 140, 140, 240],
    label: "Failed",
  },
  waiting: {
    row: 6,
    durations: [150, 150, 150, 150, 150, 260],
    label: "Waiting",
  },
  running: {
    row: 7,
    durations: [120, 120, 120, 120, 120, 220],
    label: "Working",
  },
  review: {
    row: 8,
    durations: [150, 150, 150, 150, 150, 280],
    label: "Review",
  },
});

export function frameForElapsed(durations, elapsedMs) {
  if (!Array.isArray(durations) || durations.length === 0) {
    throw new TypeError("durations must be a non-empty array");
  }
  const total = durations.reduce((sum, value) => sum + value, 0);
  if (total <= 0 || durations.some((value) => value <= 0)) {
    throw new RangeError("every frame duration must be positive");
  }
  let cursor = ((elapsedMs % total) + total) % total;
  for (let index = 0; index < durations.length; index += 1) {
    if (cursor < durations[index]) {
      return index;
    }
    cursor -= durations[index];
  }
  return durations.length - 1;
}

export function lookCellForVector(dx, dy, deadzone = 24) {
  if (!Number.isFinite(dx) || !Number.isFinite(dy) || deadzone < 0) {
    throw new TypeError("look vector and deadzone must be finite");
  }
  if (Math.hypot(dx, dy) < deadzone) {
    return null;
  }
  const clockwiseDegrees = (Math.atan2(dx, -dy) * 180) / Math.PI;
  const normalized = (clockwiseDegrees + 360) % 360;
  const directionIndex = Math.round(normalized / 22.5) % 16;
  return {
    directionIndex,
    degrees: directionIndex * 22.5,
    row: 9 + Math.floor(directionIndex / 8),
    column: directionIndex % 8,
  };
}

export function validateManifestShape(manifest) {
  const errors = [];
  if (!manifest || typeof manifest !== "object" || Array.isArray(manifest)) {
    return ["manifest must be an object"];
  }
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(manifest.id ?? "")) {
    errors.push("id must be lowercase kebab-case");
  }
  if (!String(manifest.displayName ?? "").trim()) {
    errors.push("displayName is required");
  }
  if (!String(manifest.description ?? "").trim()) {
    errors.push("description is required");
  }
  if (manifest.spriteVersionNumber !== 2) {
    errors.push("spriteVersionNumber must be 2");
  }
  if (manifest.spritesheetPath !== "spritesheet.webp") {
    errors.push("spritesheetPath must be spritesheet.webp");
  }
  return errors;
}

export class PetRuntime {
  constructor({ canvas, onFrame, onState, onError }) {
    this.canvas = canvas;
    this.context = canvas.getContext("2d", { alpha: true });
    this.onFrame = onFrame;
    this.onState = onState;
    this.onError = onError;
    this.stateName = "idle";
    this.lookCell = null;
    this.neutralLook = false;
    this.startedAt = performance.now();
    this.paused = false;
    this.reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    this.image = null;
    this.manifest = null;
    this.animationHandle = null;
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(canvas);
  }

  async load(manifestUrl) {
    try {
      const response = await fetch(manifestUrl, { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`manifest request returned ${response.status}`);
      }
      this.manifest = await response.json();
      const manifestErrors = validateManifestShape(this.manifest);
      if (manifestErrors.length) {
        throw new Error(manifestErrors.join("; "));
      }
      const atlasUrl = new URL(this.manifest.spritesheetPath, response.url);
      this.image = await this.loadImage(atlasUrl.href);
      if (
        this.image.naturalWidth !== CELL_WIDTH * ATLAS_COLUMNS ||
        this.image.naturalHeight !== CELL_HEIGHT * ATLAS_ROWS
      ) {
        throw new Error(
          `atlas is ${this.image.naturalWidth}x${this.image.naturalHeight}, expected 1536x2288`,
        );
      }
      this.resize();
      this.startedAt = performance.now();
      this.animationHandle = requestAnimationFrame((time) => this.draw(time));
      return this.manifest;
    } catch (error) {
      this.onError?.(error);
      throw error;
    }
  }

  loadImage(url) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.decoding = "async";
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("spritesheet could not be decoded"));
      image.src = url;
    });
  }

  resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const width = Math.max(1, Math.round(rect.width * ratio));
    const height = Math.max(1, Math.round(rect.height * ratio));
    if (this.canvas.width !== width || this.canvas.height !== height) {
      this.canvas.width = width;
      this.canvas.height = height;
    }
  }

  setState(name) {
    if (!(name in STATES)) {
      throw new RangeError(`unknown state: ${name}`);
    }
    this.stateName = name;
    this.lookCell = null;
    this.neutralLook = false;
    this.startedAt = performance.now();
    this.onState?.(name, STATES[name]);
  }

  setLookVector(dx, dy, deadzone = 24) {
    this.lookCell = lookCellForVector(dx, dy, deadzone);
    this.neutralLook = this.lookCell === null;
    return this.lookCell;
  }

  clearLook() {
    this.lookCell = null;
    this.neutralLook = false;
  }

  setPaused(paused) {
    this.paused = Boolean(paused);
    this.startedAt = performance.now();
  }

  draw(time) {
    if (!this.image) {
      return;
    }
    const state = STATES[this.stateName];
    const elapsed = this.paused || this.reducedMotion ? 0 : time - this.startedAt;
    const column = this.lookCell
      ? this.lookCell.column
      : this.neutralLook
        ? 6
        : frameForElapsed(state.durations, elapsed);
    const row = this.lookCell ? this.lookCell.row : this.neutralLook ? 0 : state.row;
    const width = this.canvas.width;
    const height = this.canvas.height;
    this.context.clearRect(0, 0, width, height);
    this.context.imageSmoothingEnabled = true;
    this.context.imageSmoothingQuality = "high";
    const scale = Math.min(width / CELL_WIDTH, height / CELL_HEIGHT);
    const drawWidth = CELL_WIDTH * scale;
    const drawHeight = CELL_HEIGHT * scale;
    const x = (width - drawWidth) / 2;
    const y = (height - drawHeight) / 2;
    this.context.drawImage(
      this.image,
      column * CELL_WIDTH,
      row * CELL_HEIGHT,
      CELL_WIDTH,
      CELL_HEIGHT,
      x,
      y,
      drawWidth,
      drawHeight,
    );
    this.onFrame?.({
      state: this.stateName,
      row,
      column,
      look: this.lookCell,
      paused: this.paused || this.reducedMotion,
    });
    this.animationHandle = requestAnimationFrame((next) => this.draw(next));
  }

  destroy() {
    if (this.animationHandle) {
      cancelAnimationFrame(this.animationHandle);
    }
    this.resizeObserver.disconnect();
  }
}
