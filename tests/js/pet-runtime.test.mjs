import test from "node:test";
import assert from "node:assert/strict";

import {
  frameForElapsed,
  lookCellForVector,
  validateManifestShape,
} from "../../web/pet-runtime.mjs";

test("frame timing wraps exactly at the loop boundary", () => {
  assert.equal(frameForElapsed([100, 200, 300], 0), 0);
  assert.equal(frameForElapsed([100, 200, 300], 99), 0);
  assert.equal(frameForElapsed([100, 200, 300], 100), 1);
  assert.equal(frameForElapsed([100, 200, 300], 299), 1);
  assert.equal(frameForElapsed([100, 200, 300], 300), 2);
  assert.equal(frameForElapsed([100, 200, 300], 600), 0);
});

test("look vectors map clockwise from screen-up", () => {
  assert.deepEqual(lookCellForVector(0, -100, 1), {
    directionIndex: 0,
    degrees: 0,
    row: 9,
    column: 0,
  });
  assert.equal(lookCellForVector(100, 0, 1).directionIndex, 4);
  assert.equal(lookCellForVector(0, 100, 1).directionIndex, 8);
  assert.equal(lookCellForVector(-100, 0, 1).directionIndex, 12);
  assert.equal(lookCellForVector(100, -100, 1).directionIndex, 2);
});

test("look vector deadzone falls back to neutral", () => {
  assert.equal(lookCellForVector(2, 2, 10), null);
});

test("manifest contract requires the v2 fields", () => {
  const valid = {
    id: "kiki-cyber-squirrel",
    displayName: "Kiki Cyber Squirrel",
    description: "A real pet.",
    spriteVersionNumber: 2,
    spritesheetPath: "spritesheet.webp",
  };
  assert.deepEqual(validateManifestShape(valid), []);
  assert.deepEqual(validateManifestShape({ ...valid, spriteVersionNumber: 1 }), [
    "spriteVersionNumber must be 2",
  ]);
});
