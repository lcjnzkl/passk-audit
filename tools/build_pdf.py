"""Build the paper from its Typst source and computed results."""

from pathlib import Path

import typst


ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    pdf, warnings = typst.compile_with_warnings(str(ROOT / "paper.typ"), root=str(ROOT), ignore_system_fonts=True)
    if warnings:
        raise RuntimeError("\n".join(map(str, warnings)))
    (ROOT / "paper.pdf").write_bytes(pdf)
    print(f"Built paper.pdf ({len(pdf):,} bytes)")
