#!/usr/bin/env python3
"""Deterministically render the code-native Kiki animation source.

The renderer is a clean-room CC BY-SA adaptation of Tyson Tan's documented
Kiki design concepts. It does not trace or embed either reference bitmap.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageDraw

CELL_WIDTH = 192
CELL_HEIGHT = 208
SCALE = 4
CHROMA = (0, 255, 0, 255)
GENERATOR_VERSION = 1

PALETTE = {
    "outline": "#20262F",
    "joint": "#343B46",
    "joint_light": "#4D5662",
    "white": "#F8FCFF",
    "paper_shadow": "#C7EDFF",
    "blue": "#63C9F3",
    "blue_dark": "#2599CE",
    "pink": "#FF80AE",
    "pink_dark": "#C9477D",
    "cheek": "#FFB4CE",
}

STATE_FRAMES = {
    "idle": 6,
    "running-right": 8,
    "running-left": 8,
    "waving": 4,
    "jumping": 5,
    "failed": 8,
    "waiting": 6,
    "running": 6,
    "review": 6,
}


@dataclass(frozen=True)
class Pose:
    body_y: float = 0
    tail_follows_body: bool = False
    head_dx: float = 0
    head_dy: float = 0
    gaze_x: float = 0
    gaze_y: float = 0
    blink: float = 0
    ear_drop: float = 0
    tail_sway: float = 0
    arm_left: float = -8
    arm_right: float = 8
    leg_left: float = -4
    leg_right: float = 4
    bend_left: float = 4
    bend_right: float = -4
    mouth: str = "smile"


def _s(value: float) -> int:
    return round(value * SCALE)


def _box(values: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return tuple(_s(value) for value in values)


def _points(values: list[tuple[float, float]]) -> list[tuple[int, int]]:
    return [(_s(x), _s(y)) for x, y in values]


def _line(
    draw: ImageDraw.ImageDraw,
    values: list[tuple[float, float]],
    *,
    fill: str,
    width: float,
) -> None:
    draw.line(_points(values), fill=fill, width=_s(width), joint="curve")
    radius = width / 2
    for x, y in (values[0], values[-1]):
        draw.ellipse(_box((x - radius, y - radius, x + radius, y + radius)), fill=fill)


def _bezier(
    start: tuple[float, float],
    first: tuple[float, float],
    second: tuple[float, float],
    end: tuple[float, float],
    steps: int = 24,
) -> list[tuple[float, float]]:
    result = []
    for index in range(steps + 1):
        t = index / steps
        inverse = 1 - t
        x = (
            inverse**3 * start[0]
            + 3 * inverse**2 * t * first[0]
            + 3 * inverse * t**2 * second[0]
            + t**3 * end[0]
        )
        y = (
            inverse**3 * start[1]
            + 3 * inverse**2 * t * first[1]
            + 3 * inverse * t**2 * second[1]
            + t**3 * end[1]
        )
        result.append((x, y))
    return result


def _draw_tail(draw: ImageDraw.ImageDraw, pose: Pose) -> None:
    sway = pose.tail_sway
    body_y = pose.body_y

    def tail_y(value: float, original_factor: float) -> float:
        factor = 1 if pose.tail_follows_body else original_factor
        return value + body_y * factor

    first = _bezier(
        (123, tail_y(158, 1)),
        (157 + sway, tail_y(150, 1)),
        (169 + sway, tail_y(103, 0.5)),
        (146 + sway, tail_y(76, 0)),
    )
    second = _bezier(
        first[-1],
        (124 + sway, tail_y(55, 0)),
        (139 + sway, tail_y(42, 0)),
        (153 + sway, tail_y(63, 0)),
    )
    path = first + second[1:]
    _line(draw, path, fill=PALETTE["outline"], width=38)
    _line(draw, path, fill=PALETTE["blue"], width=32)
    _line(draw, path, fill=PALETTE["white"], width=23)
    highlight = path[16:36]
    _line(draw, highlight, fill=PALETTE["paper_shadow"], width=5)


def _jointed_leg(
    draw: ImageDraw.ImageDraw,
    *,
    hip: tuple[float, float],
    angle: float,
    bend: float,
    front: bool,
) -> None:
    radians = math.radians(angle)
    knee = (
        hip[0] + math.sin(radians) * 24,
        hip[1] + math.cos(radians) * 24,
    )
    lower_angle = math.radians(angle + bend)
    foot = (
        knee[0] + math.sin(lower_angle) * 24,
        knee[1] + math.cos(lower_angle) * 24,
    )
    _line(draw, [hip, knee], fill=PALETTE["outline"], width=19)
    _line(draw, [hip, knee], fill=PALETTE["joint"], width=14)
    _line(draw, [knee, foot], fill=PALETTE["outline"], width=21)
    _line(draw, [knee, foot], fill=PALETTE["white"], width=15)
    _line(
        draw,
        [(knee[0] - 4, knee[1]), (knee[0] + 4, knee[1])],
        fill=PALETTE["pink" if front else "blue"],
        width=3,
    )
    direction = 1 if angle >= 0 else -1
    shoe = [
        (foot[0] - 8, foot[1] - 4),
        (foot[0] + 5, foot[1] - 4),
        (foot[0] + 9 * direction, foot[1] + 5),
        (foot[0] - 7, foot[1] + 6),
    ]
    draw.polygon(_points(shoe), fill=PALETTE["white"])
    draw.line(
        _points(shoe + [shoe[0]]),
        fill=PALETTE["outline"],
        width=_s(2.5),
        joint="curve",
    )
    draw.line(
        _points([(foot[0] - 5, foot[1] + 2), (foot[0] + 5, foot[1] + 2)]),
        fill=PALETTE["blue_dark"],
        width=_s(2),
    )


def _jointed_arm(
    draw: ImageDraw.ImageDraw,
    *,
    shoulder: tuple[float, float],
    angle: float,
    accent: str,
) -> None:
    radians = math.radians(angle)
    elbow = (
        shoulder[0] + math.sin(radians) * 20,
        shoulder[1] + math.cos(radians) * 20,
    )
    hand = (
        elbow[0] + math.sin(radians) * 14,
        elbow[1] + math.cos(radians) * 14,
    )
    _line(draw, [shoulder, elbow], fill=PALETTE["outline"], width=18)
    _line(draw, [shoulder, elbow], fill=PALETTE["white"], width=13)
    _line(draw, [elbow, hand], fill=PALETTE["outline"], width=13)
    _line(draw, [elbow, hand], fill=PALETTE["joint"], width=9)
    _line(
        draw,
        [
            (elbow[0] - math.cos(radians) * 5, elbow[1] + math.sin(radians) * 5),
            (elbow[0] + math.cos(radians) * 5, elbow[1] - math.sin(radians) * 5),
        ],
        fill=PALETTE[accent],
        width=3,
    )
    draw.ellipse(
        _box((hand[0] - 6, hand[1] - 6, hand[0] + 6, hand[1] + 6)),
        fill=PALETTE["outline"],
    )
    draw.ellipse(
        _box((hand[0] - 4, hand[1] - 4, hand[0] + 4, hand[1] + 4)),
        fill=PALETTE["joint"],
    )


def _draw_bud_ear(
    draw: ImageDraw.ImageDraw,
    *,
    center_x: float,
    center_y: float,
    flip: int,
    drop: float,
) -> None:
    top = center_y - 18 + drop
    outer = [
        (center_x, center_y + 15),
        (center_x - 17 * flip, center_y + 4),
        (center_x - 12 * flip, top + 8),
        (center_x - 3 * flip, top),
        (center_x + 8 * flip, top + 10),
        (center_x + 16 * flip, center_y + 4),
    ]
    draw.polygon(_points(outer), fill=PALETTE["white"])
    draw.line(
        _points(outer + [outer[0]]),
        fill=PALETTE["outline"],
        width=_s(3),
        joint="curve",
    )
    inner = [
        (center_x - 8 * flip, center_y + 4),
        (center_x - 6 * flip, top + 10),
        (center_x, top + 6),
        (center_x + 8 * flip, center_y + 4),
        (center_x, center_y + 9),
    ]
    draw.polygon(_points(inner), fill=PALETTE["joint"])
    tip = [
        (center_x - 5 * flip, top + 9),
        (center_x, top + 5),
        (center_x + 5 * flip, top + 11),
        (center_x, top + 14),
    ]
    draw.polygon(_points(tip), fill=PALETTE["pink" if flip < 0 else "blue"])


def _draw_flower_pupil(
    draw: ImageDraw.ImageDraw,
    *,
    center_x: float,
    center_y: float,
    radius: float = 2.6,
) -> None:
    for angle in range(0, 360, 90):
        radians = math.radians(angle)
        x = center_x + math.cos(radians) * radius
        y = center_y + math.sin(radians) * radius
        draw.ellipse(
            _box((x - 2.1, y - 2.1, x + 2.1, y + 2.1)),
            fill=PALETTE["pink"],
        )
    draw.ellipse(
        _box((center_x - 2, center_y - 2, center_x + 2, center_y + 2)),
        fill=PALETTE["blue_dark"],
    )
    draw.ellipse(
        _box((center_x - 0.7, center_y - 1.1, center_x + 0.7, center_y + 0.3)),
        fill=PALETTE["white"],
    )


def _draw_face(draw: ImageDraw.ImageDraw, pose: Pose) -> None:
    head_x = pose.head_dx
    head_y = pose.body_y + pose.head_dy
    left_center = (80 + head_x, 85 + head_y)
    right_center = (111 + head_x, 85 + head_y)
    if pose.blink >= 0.9:
        for center_x, center_y in (left_center, right_center):
            draw.arc(
                _box((center_x - 9, center_y - 3, center_x + 9, center_y + 7)),
                200,
                340,
                fill=PALETTE["outline"],
                width=_s(3),
            )
    else:
        eye_height = max(2.4, 11 * (1 - pose.blink * 0.75))
        for center_x, center_y in (left_center, right_center):
            draw.ellipse(
                _box(
                    (
                        center_x - 10,
                        center_y - eye_height,
                        center_x + 10,
                        center_y + eye_height,
                    )
                ),
                fill=PALETTE["white"],
                outline=PALETTE["outline"],
                width=_s(2.5),
            )
            pupil_x = center_x + pose.gaze_x
            pupil_y = center_y + pose.gaze_y
            _draw_flower_pupil(
                draw,
                center_x=pupil_x,
                center_y=pupil_y,
                radius=2.4,
            )
    draw.ellipse(
        _box((68 + head_x, 98 + head_y, 76 + head_x, 103 + head_y)),
        fill=PALETTE["cheek"],
    )
    draw.ellipse(
        _box((115 + head_x, 98 + head_y, 123 + head_x, 103 + head_y)),
        fill=PALETTE["cheek"],
    )
    if pose.mouth == "sad":
        draw.arc(
            _box((91 + head_x, 99 + head_y, 101 + head_x, 109 + head_y)),
            195,
            345,
            fill=PALETTE["pink_dark"],
            width=_s(2),
        )
    elif pose.mouth == "focus":
        _line(
            draw,
            [(92 + head_x, 106 + head_y), (100 + head_x, 106 + head_y)],
            fill=PALETTE["pink_dark"],
            width=1.6,
        )
    else:
        draw.arc(
            _box((90 + head_x, 99 + head_y, 102 + head_x, 109 + head_y)),
            10,
            170,
            fill=PALETTE["pink_dark"],
            width=_s(2),
        )


def _draw_kiki_high_res(pose: Pose) -> Image.Image:
    image = Image.new("RGBA", (_s(CELL_WIDTH), _s(CELL_HEIGHT)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    body_y = pose.body_y
    head_x = pose.head_dx
    head_y = body_y + pose.head_dy

    _draw_tail(draw, pose)

    _jointed_leg(
        draw,
        hip=(84, 148 + body_y),
        angle=pose.leg_left,
        bend=pose.bend_left,
        front=False,
    )
    _jointed_leg(
        draw,
        hip=(108, 148 + body_y),
        angle=pose.leg_right,
        bend=pose.bend_right,
        front=True,
    )

    _jointed_arm(
        draw,
        shoulder=(70, 119 + body_y),
        angle=pose.arm_left,
        accent="blue",
    )
    _jointed_arm(
        draw,
        shoulder=(122, 119 + body_y),
        angle=pose.arm_right,
        accent="pink",
    )

    torso = [
        (76, 111 + body_y),
        (116, 111 + body_y),
        (126, 150 + body_y),
        (111, 163 + body_y),
        (80, 163 + body_y),
        (66, 150 + body_y),
    ]
    draw.polygon(_points(torso), fill=PALETTE["white"])
    draw.line(
        _points(torso + [torso[0]]),
        fill=PALETTE["outline"],
        width=_s(3),
        joint="curve",
    )
    draw.polygon(
        _points(
            [
                (68, 145 + body_y),
                (80, 155 + body_y),
                (77, 165 + body_y),
                (62, 154 + body_y),
            ]
        ),
        fill=PALETTE["paper_shadow"],
    )
    draw.polygon(
        _points(
            [
                (124, 144 + body_y),
                (112, 156 + body_y),
                (116, 164 + body_y),
                (132, 153 + body_y),
            ]
        ),
        fill=PALETTE["paper_shadow"],
    )
    draw.line(
        _points([(78, 155 + body_y), (114, 155 + body_y)]),
        fill=PALETTE["pink"],
        width=_s(3),
    )

    chest_x, chest_y = 96, 123 + body_y
    for angle in range(0, 360, 90):
        radians = math.radians(angle)
        x = chest_x + math.cos(radians) * 5
        y = chest_y + math.sin(radians) * 5
        draw.ellipse(_box((x - 4, y - 4, x + 4, y + 4)), fill=PALETTE["white"])
    draw.ellipse(
        _box((chest_x - 4, chest_y - 4, chest_x + 4, chest_y + 4)),
        fill=PALETTE["outline"],
    )
    draw.ellipse(
        _box((chest_x - 2, chest_y - 2, chest_x + 2, chest_y + 2)),
        fill=PALETTE["pink"],
    )

    _draw_bud_ear(
        draw,
        center_x=72 + head_x,
        center_y=48 + head_y,
        flip=-1,
        drop=pose.ear_drop,
    )
    _draw_bud_ear(
        draw,
        center_x=120 + head_x,
        center_y=48 + head_y,
        flip=1,
        drop=pose.ear_drop,
    )

    draw.ellipse(
        _box((56 + head_x, 48 + head_y, 136 + head_x, 118 + head_y)),
        fill=PALETTE["outline"],
    )
    draw.ellipse(
        _box((60 + head_x, 51 + head_y, 132 + head_x, 115 + head_y)),
        fill=PALETTE["white"],
    )
    draw.polygon(
        _points(
            [
                (60 + head_x, 70 + head_y),
                (69 + head_x, 52 + head_y),
                (79 + head_x, 62 + head_y),
                (72 + head_x, 91 + head_y),
            ]
        ),
        fill=PALETTE["joint"],
    )
    draw.polygon(
        _points(
            [
                (132 + head_x, 70 + head_y),
                (123 + head_x, 52 + head_y),
                (114 + head_x, 62 + head_y),
                (121 + head_x, 91 + head_y),
            ]
        ),
        fill=PALETTE["joint"],
    )
    _draw_face(draw, pose)

    bangs = [
        [
            (70 + head_x, 60 + head_y),
            (88 + head_x, 48 + head_y),
            (92 + head_x, 68 + head_y),
            (79 + head_x, 78 + head_y),
        ],
        [
            (86 + head_x, 51 + head_y),
            (101 + head_x, 45 + head_y),
            (99 + head_x, 74 + head_y),
            (91 + head_x, 82 + head_y),
        ],
        [
            (99 + head_x, 48 + head_y),
            (119 + head_x, 58 + head_y),
            (112 + head_x, 80 + head_y),
            (99 + head_x, 72 + head_y),
        ],
    ]
    for lock in bangs:
        draw.polygon(_points(lock), fill=PALETTE["paper_shadow"])
        draw.line(
            _points(lock + [lock[0]]),
            fill=PALETTE["outline"],
            width=_s(2),
            joint="curve",
        )
    draw.line(
        _points([(77 + head_x, 57 + head_y), (92 + head_x, 50 + head_y)]),
        fill=PALETTE["blue"],
        width=_s(2),
    )

    return image


def render_frame(pose: Pose) -> Image.Image:
    high_res = _draw_kiki_high_res(pose)
    return high_res.resize(
        (CELL_WIDTH, CELL_HEIGHT),
        Image.Resampling.LANCZOS,
    )


def _phase(index: int, count: int) -> float:
    return math.sin(index / count * math.tau)


def state_pose(state: str, index: int) -> Pose:
    count = STATE_FRAMES[state]
    phase = _phase(index, count)
    if state == "idle":
        blink = 1 if index == 2 else (0.45 if index in {1, 3} else 0)
        return Pose(
            body_y=-0.7 * max(0, phase),
            blink=blink,
            tail_sway=phase * 1.5,
            gaze_x=phase * 0.6,
        )
    if state in {"running-right", "running-left"}:
        direction = 1 if state == "running-right" else -1
        stride = phase * 25
        return Pose(
            body_y=-abs(phase) * 2,
            head_dx=direction * 2.5,
            gaze_x=direction * 3,
            tail_sway=-direction * 3 - phase * 2,
            arm_left=-direction * stride * 0.75,
            arm_right=direction * stride * 0.75,
            leg_left=direction * stride,
            leg_right=-direction * stride,
            bend_left=-direction * 10,
            bend_right=direction * 10,
            mouth="focus",
        )
    if state == "waving":
        wave_angles = (20, 118, 148, 108)
        return Pose(
            arm_right=wave_angles[index],
            head_dx=1,
            gaze_x=2,
            tail_sway=(0, 2, -1, 1)[index],
        )
    if state == "jumping":
        height = (10, -3, -11, -4, 4)[index]
        leg_spread = (38, 5, 26, 9, 9)[index]
        arm_left = (-48, -58, -130, -55, -8)[index]
        arm_right = (48, 58, 130, 55, 8)[index]
        bend = (45, 12, 38, 18, 12)[index]
        return Pose(
            body_y=height,
            tail_follows_body=True,
            head_dy=-1 if index == 2 else 0,
            arm_left=arm_left,
            arm_right=arm_right,
            leg_left=-leg_spread,
            leg_right=leg_spread,
            bend_left=bend,
            bend_right=-bend,
            tail_sway=(0, -2, -5, -2, 0)[index],
        )
    if state == "failed":
        progress = index / (count - 1)
        return Pose(
            body_y=progress * 5,
            head_dy=progress * 4,
            gaze_y=progress * 4,
            blink=0.3 if index == count - 1 else 0,
            ear_drop=progress * 8,
            tail_sway=-progress * 5,
            arm_left=-10 - progress * 20,
            arm_right=10 + progress * 20,
            leg_left=-4 + progress * 6,
            leg_right=4 - progress * 6,
            mouth="sad",
        )
    if state == "waiting":
        return Pose(
            head_dx=phase,
            gaze_x=phase * 2,
            ear_drop=max(0, -phase),
            tail_sway=phase * 2,
            arm_left=28 + phase * 4,
            arm_right=-28 - phase * 4,
            mouth="focus",
        )
    if state == "running":
        tap = 18 if index % 2 == 0 else -18
        return Pose(
            body_y=-abs(phase),
            gaze_x=phase * 3,
            gaze_y=-1,
            arm_left=22 + tap,
            arm_right=-22 - tap,
            tail_sway=-phase * 2,
            mouth="focus",
        )
    if state == "review":
        scan = (-3, -1.5, 0, 2, 3, 0)[index]
        return Pose(
            head_dx=scan * 0.6,
            head_dy=-1,
            gaze_x=scan,
            gaze_y=(0, -1, -2, -1, 0, 1)[index],
            arm_left=-38,
            arm_right=38,
            tail_sway=-scan * 0.5,
            mouth="focus",
        )
    raise ValueError(f"unknown state: {state}")


def look_pose(degrees: float) -> Pose:
    radians = math.radians(degrees)
    horizontal = math.sin(radians)
    vertical = -math.cos(radians)
    return Pose(
        head_dx=horizontal * 2.8,
        head_dy=vertical * 2.2,
        gaze_x=horizontal * 4.2,
        gaze_y=vertical * 4,
        ear_drop=max(0, -vertical) * 1.5,
        tail_sway=-horizontal * 2,
        arm_left=-8 - horizontal * 2,
        arm_right=8 - horizontal * 2,
        mouth="focus",
    )


def _on_chroma(frame: Image.Image) -> Image.Image:
    background = Image.new("RGBA", frame.size, CHROMA)
    background.alpha_composite(frame)
    return background


def _strip(frames: list[Image.Image]) -> Image.Image:
    result = Image.new(
        "RGBA",
        (len(frames) * CELL_WIDTH, CELL_HEIGHT),
        CHROMA,
    )
    for index, frame in enumerate(frames):
        result.alpha_composite(_on_chroma(frame), (index * CELL_WIDTH, 0))
    return result


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(run_dir: Path) -> dict[str, object]:
    decoded = run_dir / "decoded"
    references = run_dir / "references"
    qa = run_dir / "qa"
    decoded.mkdir(parents=True, exist_ok=True)
    references.mkdir(parents=True, exist_ok=True)
    qa.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []
    base = _on_chroma(render_frame(state_pose("idle", 0)))
    base_path = decoded / "base.png"
    canonical_path = references / "canonical-base.png"
    base.save(base_path, "PNG", optimize=False)
    base.save(canonical_path, "PNG", optimize=False)
    outputs.extend((base_path, canonical_path))

    for state, count in STATE_FRAMES.items():
        frames = [render_frame(state_pose(state, index)) for index in range(count)]
        path = decoded / f"{state}.png"
        _strip(frames).save(path, "PNG", optimize=False)
        outputs.append(path)

    cardinal_degrees = (0, 90, 180, 270)
    cardinal_path = decoded / "look-cardinals.png"
    _strip([render_frame(look_pose(value)) for value in cardinal_degrees]).save(
        cardinal_path,
        "PNG",
        optimize=False,
    )
    outputs.append(cardinal_path)

    row_9 = tuple(index * 22.5 for index in range(8))
    row_10 = tuple(index * 22.5 for index in range(8, 16))
    row_9_path = decoded / "look-row-9.png"
    row_10_path = decoded / "look-row-10.png"
    _strip([render_frame(look_pose(value)) for value in row_9]).save(
        row_9_path,
        "PNG",
        optimize=False,
    )
    _strip([render_frame(look_pose(value)) for value in row_10]).save(
        row_10_path,
        "PNG",
        optimize=False,
    )
    outputs.extend((row_9_path, row_10_path))

    summary = {
        "schemaVersion": 1,
        "generatorVersion": GENERATOR_VERSION,
        "character": "Kiki the Cyber Squirrel",
        "designer": "Tyson Tan",
        "license": "CC-BY-SA-4.0",
        "officialDesignSource": "https://krita.org/en/about/mascot/",
        "cell": {"width": CELL_WIDTH, "height": CELL_HEIGHT},
        "chromaKey": "#00FF00",
        "states": STATE_FRAMES,
        "lookDirections": [index * 22.5 for index in range(16)],
        "outputs": {
            str(path.relative_to(run_dir)).replace("\\", "/"): {
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
            for path in sorted(outputs)
        },
        "poseExamples": {
            "idle": asdict(state_pose("idle", 0)),
            "look090": asdict(look_pose(90)),
            "look270": asdict(look_pose(270)),
        },
    }
    summary_path = qa / "code-native-source.json"
    summary_path.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    summary = generate(args.run_dir.resolve())
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
