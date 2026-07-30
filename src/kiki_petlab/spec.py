"""The documented Codex v2 pet geometry and animation contract."""

from __future__ import annotations

from dataclasses import dataclass

PET_FORMAT_VERSION = 2
ATLAS_COLUMNS = 8
ATLAS_ROWS = 11
CELL_WIDTH = 192
CELL_HEIGHT = 208
ATLAS_WIDTH = ATLAS_COLUMNS * CELL_WIDTH
ATLAS_HEIGHT = ATLAS_ROWS * CELL_HEIGHT


@dataclass(frozen=True)
class AnimationState:
    name: str
    row: int
    frames: int
    durations_ms: tuple[int, ...]
    purpose: str


ANIMATION_STATES = (
    AnimationState(
        "idle",
        0,
        6,
        (280, 110, 110, 140, 140, 320),
        "Calm breathing and blinking",
    ),
    AnimationState(
        "running-right",
        1,
        8,
        (120, 120, 120, 120, 120, 120, 120, 220),
        "Locomotion toward the right",
    ),
    AnimationState(
        "running-left",
        2,
        8,
        (120, 120, 120, 120, 120, 120, 120, 220),
        "Locomotion toward the left",
    ),
    AnimationState(
        "waving",
        3,
        4,
        (140, 140, 140, 280),
        "Greeting or attention gesture",
    ),
    AnimationState(
        "jumping",
        4,
        5,
        (140, 140, 140, 140, 280),
        "Anticipation, lift, peak, descent, settle",
    ),
    AnimationState(
        "failed",
        5,
        8,
        (140, 140, 140, 140, 140, 140, 140, 240),
        "Readable error or deflated reaction",
    ),
    AnimationState(
        "waiting",
        6,
        6,
        (150, 150, 150, 150, 150, 260),
        "Waiting for approval, help, or user input",
    ),
    AnimationState(
        "running",
        7,
        6,
        (120, 120, 120, 120, 120, 220),
        "Active task processing",
    ),
    AnimationState(
        "review",
        8,
        6,
        (150, 150, 150, 150, 150, 280),
        "Focused inspection of completed work",
    ),
)

ANIMATION_BY_NAME = {state.name: state for state in ANIMATION_STATES}

LOOK_DIRECTIONS = tuple(index * 22.5 for index in range(16))
LOOK_ROWS = (9, 10)
NEUTRAL_CELL = (0, 6)
