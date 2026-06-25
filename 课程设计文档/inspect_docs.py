from pathlib import Path
import sys

from docx import Document


def main():
    for arg in sys.argv[1:]:
        path = Path(arg)
        print(f"\n===== {path.name} =====")
        doc = Document(path)
        for i, p in enumerate(doc.paragraphs[:120], 1):
            text = p.text.strip()
            if text:
                print(f"P{i}: {text}")
        for ti, table in enumerate(doc.tables[:8], 1):
            print(f"\n[TABLE {ti}]")
            for row in table.rows[:20]:
                print(" | ".join(cell.text.replace("\n", "\\n") for cell in row.cells))


if __name__ == "__main__":
    main()
