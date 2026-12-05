"""Dev runner: executes the code cells of tools/notebook_src.txt in one process (no kernel) and prints outputs.
Usage: python tools/dev_run.py [--from N]   (cells numbered as in the source)"""
import ast, sys, os, io, contextlib
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_notebook import parse, SRC  # noqa: E402

os.chdir(Path(__file__).resolve().parents[1] / "notebooks")
cells = parse(SRC.read_text(encoding="utf-8"))
g = {"__name__": "__main__"}
import matplotlib.pyplot as plt  # noqa: E402
for i, (kind, src) in enumerate(cells):
    if kind != "code":
        continue
    print(f"\n===== cell {i}: {src.splitlines()[0][:90] if src else ''}")
    tree = ast.parse(src)
    last = tree.body[-1] if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    if last is not None:
        tree.body = tree.body[:-1]
    exec(compile(tree, f"cell{i}", "exec"), g)
    if last is not None:
        val = eval(compile(ast.Expression(last.value), f"cell{i}", "eval"), g)
        if val is not None:
            with __import__("pandas").option_context("display.max_rows", 60, "display.width", 200):
                print(val)
    plt.close("all")

