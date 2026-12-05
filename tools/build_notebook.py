"""
build_notebook.py — turns tools/notebook_src.txt into notebooks/eda_place_laurier.ipynb and executes it.

Source format: cells separated by lines that are exactly '#%% md' or '#%% code'.
Usage:  python tools/build_notebook.py            (build + execute)
        python tools/build_notebook.py --no-exec  (build only)
"""
from __future__ import annotations

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "notebook_src.txt"
OUT = ROOT / "notebooks" / "eda_place_laurier.ipynb"


def parse(text: str) -> list:
    cells, kind, buf = [], None, []
    for line in text.splitlines():
        if line.strip() in ("#%% md", "#%% code"):
            if kind is not None:
                cells.append((kind, "\n".join(buf).strip("\n")))
            kind, buf = line.strip()[4:], []
        else:
            buf.append(line)
    if kind is not None:
        cells.append((kind, "\n".join(buf).strip("\n")))
    return cells


def main() -> None:
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    for kind, src in parse(SRC.read_text(encoding="utf-8")):
        nb.cells.append(nbformat.v4.new_markdown_cell(src) if kind == "md" else nbformat.v4.new_code_cell(src))
    if "--no-exec" not in sys.argv:
        NotebookClient(nb, timeout=900, kernel_name="python3",
                       resources={"metadata": {"path": str(ROOT / "notebooks")}}).execute()
    nbformat.write(nb, OUT)
    print(f"wrote {OUT} ({len(nb.cells)} cells)")


if __name__ == "__main__":
    main()

