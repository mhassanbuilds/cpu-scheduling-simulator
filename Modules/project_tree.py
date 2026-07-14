from pathlib import Path

# Change "." if your project is in another folder
root = Path(".")

# Ignore these folders/files
ignore_dirs = {
    "__pycache__",
    ".git",
    ".ipynb_checkpoints",
    "venv",
    ".venv",
    "env",
    "node_modules",
    ".idea",
    ".vscode",
    "build",
    "dist"
}

ignore_suffixes = {
    ".pyc",
    ".pyo",
    ".log"
}

def print_tree(path, prefix=""):
    items = sorted(
        path.iterdir(),
        key=lambda p: (p.is_file(), p.name.lower())
    )

    items = [
        p for p in items
        if p.name not in ignore_dirs
        and p.suffix not in ignore_suffixes
    ]

    for i, item in enumerate(items):
        connector = "└── " if i == len(items)-1 else "├── "
        print(prefix + connector + item.name)

        if item.is_dir():
            extension = "    " if i == len(items)-1 else "│   "
            print_tree(item, prefix + extension)

print(f"\nProject: {root.resolve().name}\n")
print(root.resolve().name)
print_tree(root)