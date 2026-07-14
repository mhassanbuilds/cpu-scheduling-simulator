import ast
from pathlib import Path

root = Path(".")

ignore = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "env",
    ".ipynb_checkpoints"
}

for py_file in root.rglob("*.py"):

    if any(part in ignore for part in py_file.parts):
        continue

    print("=" * 80)
    print(py_file.relative_to(root))
    print("=" * 80)

    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"))

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                print(f"\n📦 Class: {node.name}")

                for child in node.body:
                    if isinstance(child, ast.FunctionDef):
                        print(f"   └── {child.name}()")

            elif isinstance(node, ast.FunctionDef):
                print(f"\n🔹 Function: {node.name}()")

    except Exception as e:
        print("Error:", e)

    print()