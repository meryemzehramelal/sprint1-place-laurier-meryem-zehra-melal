"""Print the text outputs of the executed notebook (for review). Usage: python tools/dump_outputs.py [start_cell]"""
import sys
from pathlib import Path
import nbformat

nb = nbformat.read(Path(__file__).resolve().parents[1] / "notebooks" / "eda_place_laurier.ipynb", as_version=4)
start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
for i, c in enumerate(nb.cells):
    if i < start or c.cell_type != "code":
        continue
    print(f"===== cell {i}: {c.source.splitlines()[0][:80] if c.source else ''}")
    for o in c.get("outputs", []):
        if o.output_type == "stream":
            print(o.text[:4000])
        elif o.output_type in ("execute_result", "display_data") and "text/plain" in o.get("data", {}):
            print(o["data"]["text/plain"][:4000])
        elif o.output_type == "error":
            print("ERROR", o.ename, o.evalue)

