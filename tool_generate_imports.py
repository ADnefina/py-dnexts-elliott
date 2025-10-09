import os
import re

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
OUTPUT_IMPORTS_FILE = "imports.py"


def find_classes_in_file(filepath):
    """返回该 .py 文件中定义的所有类名"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    return re.findall(r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\b", content, re.MULTILINE)


def scan_and_generate_imports():
    for dirpath, dirnames, filenames in os.walk(SRC_DIR):
        # rel_dir = os.path.relpath(dirpath, ROOT_DIR)
        init_path = os.path.join(dirpath, OUTPUT_IMPORTS_FILE)

        all_imports_functions = []

        for filename in filenames:
            if filename.endswith(".py") and filename != OUTPUT_IMPORTS_FILE:
                module_path = os.path.join(dirpath, filename)
                module_name = os.path.splitext(filename)[0]
                classes = find_classes_in_file(module_path)

                for cls in classes:
                    # def get_UpFlatStructure():
                    #     from structures.up_flat_structure import FlatStructure

                    #     return FlatStructure
                    func = f"def get_{cls}():\n"
                    func += f"\tfrom .{module_name} import {cls}\n"
                    func += f"\treturn {cls}\n\n"
                    all_imports_functions.append(func)

        if all_imports_functions:
            with open(init_path, "w", encoding="utf-8") as f:
                f.write("\n".join(all_imports_functions) + "\n")

            print(f"⚡️ {os.path.relpath(init_path, ROOT_DIR)}")


#
if __name__ == "__main__":
    print("")
    print(f"🦄 Scan all .py files in the ./src and generate {OUTPUT_IMPORTS_FILE} files:")
    scan_and_generate_imports()
    print(f"✅ generation of {OUTPUT_IMPORTS_FILE} files has been completed.")
    print("")
