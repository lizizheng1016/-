from __future__ import annotations

from pathlib import Path


FIVE_CLASSES = ["happy", "sad", "angry", "surprise", "neutral"]
IGNORED_CLASSES = ["disgust", "fear"]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def count_images(folder: Path) -> int:
    if not folder.exists():
        return 0
    return sum(1 for path in folder.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def main() -> None:
    root = Path("data")
    total_used = 0
    print(f"Root: {root.resolve()}")
    for split in ["train", "test"]:
        print(f"\n{split}:")
        split_total = 0
        for name in FIVE_CLASSES:
            count = count_images(root / split / name)
            split_total += count
            print(f"  {name:8s} {count:5d}")
        total_used += split_total
        print(f"  {'used total':8s} {split_total:5d}")
        ignored_total = sum(count_images(root / split / name) for name in IGNORED_CLASSES)
        print(f"  {'ignored':8s} {ignored_total:5d}  (disgust + fear)")
    print(f"\nFive-class images used by project: {total_used}")
    if total_used >= 5000:
        print("OK: image-folder dataset is large enough for the formal course task.")
    else:
        print("WARNING: fewer than 5000 images.")


if __name__ == "__main__":
    main()
