import os
import re

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")


def find_classes_in_file(filepath):
    """返回该 .py 文件中定义的所有类名"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    return re.findall(r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\b", content, re.MULTILINE)


def scan_and_generate_init():
    for dirpath, dirnames, filenames in os.walk(SRC_DIR):
        # rel_dir = os.path.relpath(dirpath, ROOT_DIR)
        init_path = os.path.join(dirpath, "__init__.py")

        import_lines = []
        all_classes = []

        for filename in filenames:
            if filename.endswith(".py") and filename != "__init__.py":
                module_path = os.path.join(dirpath, filename)
                module_name = os.path.splitext(filename)[0]
                classes = find_classes_in_file(module_path)

                for cls in classes:
                    import_lines.append(f"from .{module_name} import {cls}")
                    all_classes.append(f'"{cls}"')

        if import_lines:
            with open(init_path, "w", encoding="utf-8") as f:
                f.write("\n".join(import_lines) + "\n")
                f.write(f'\n__all__ = [{", ".join(all_classes)}]\n')

            print(f"⚡️ {os.path.relpath(init_path, ROOT_DIR)}")


if __name__ == "__main__":
    print("")
    print("🦄 Scan all .py files in the ./src and generate __init__.py files:")
    scan_and_generate_init()
    print("✅ generation of __init__.py files has been completed.")
    print("")
