from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path


LABELS = {
    "angry": 0,
    "happy": 3,
    "sad": 4,
    "surprise": 5,
    "neutral": 6,
}


def draw_demo_face(label: str, rng: random.Random) -> list[int]:
    size = 48
    pixels = [[rng.randint(15, 35) for _ in range(size)] for _ in range(size)]

    cx, cy = 24 + rng.randint(-2, 2), 24 + rng.randint(-2, 2)
    radius = 18 + rng.randint(-1, 1)
    for y in range(size):
        for x in range(size):
            d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            if d <= radius:
                pixels[y][x] = 160 + rng.randint(-14, 14)

    def dot(x0: int, y0: int, value: int = 35, r: int = 2) -> None:
        for yy in range(y0 - r, y0 + r + 1):
            for xx in range(x0 - r, x0 + r + 1):
                if 0 <= xx < size and 0 <= yy < size and (xx - x0) ** 2 + (yy - y0) ** 2 <= r * r:
                    pixels[yy][xx] = value

    def line(x1: int, y1: int, x2: int, y2: int, value: int = 35) -> None:
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for i in range(steps + 1):
            t = i / steps
            x = round(x1 + (x2 - x1) * t)
            y = round(y1 + (y2 - y1) * t)
            dot(x, y, value=value, r=1)

    dot(17, 19)
    dot(31, 19)
    line(23, 23, 24, 27, value=80)

    if label == "happy":
        for dx in range(-9, 10):
            y = 31 + round(0.05 * dx * dx)
            dot(24 + dx, y, value=45, r=1)
    elif label == "sad":
        for dx in range(-9, 10):
            y = 36 - round(0.05 * dx * dx)
            dot(24 + dx, y, value=45, r=1)
    elif label == "angry":
        line(13, 15, 21, 18)
        line(27, 18, 35, 15)
        line(18, 34, 30, 34)
    elif label == "surprise":
        dot(24, 33, value=35, r=5)
        dot(24, 33, value=170, r=2)
    else:
        line(18, 34, 30, 34)

    return [min(255, max(0, pixels[y][x])) for y in range(size) for x in range(size)]


def usage_for_index(i: int, per_class: int) -> str:
    ratio = i / per_class
    if ratio < 0.7:
        return "Training"
    if ratio < 0.9:
        return "PublicTest"
    return "PrivateTest"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a tiny FER2013-like demo CSV.")
    parser.add_argument("--out", default="data/demo_fer2013.csv")
    parser.add_argument("--per-class", type=int, default=60)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for label, emotion_id in LABELS.items():
        for i in range(args.per_class):
            pixels = draw_demo_face(label, rng)
            rows.append(
                {
                    "emotion": emotion_id,
                    "pixels": " ".join(str(v) for v in pixels),
                    "Usage": usage_for_index(i, args.per_class),
                }
            )
    rng.shuffle(rows)

    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["emotion", "pixels", "Usage"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} demo rows to {out}")


if __name__ == "__main__":
    main()
