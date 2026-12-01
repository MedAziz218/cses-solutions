"""Portable executable fixtures for the offline integration checks."""

import os
from pathlib import Path
import shutil
import subprocess


EXE_SUFFIX = ".exe" if os.name == "nt" else ""
ROOT = Path(__file__).resolve().parents[1]


def copy_project_config(root):
    for name in ("justfile", "pyproject.toml", "uv.lock", ".python-version"):
        shutil.copyfile(ROOT / name, root / name)


def workspace_env():
    env = os.environ.copy()
    for key in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "UV_PROJECT", "UV_WORKING_DIR"):
        env.pop(key, None)
    return env


def compile_program(folder, name, source):
    path = Path(folder) / (name + ".cpp")
    path.write_text(source)
    binary = path.with_suffix(EXE_SUFFIX)
    subprocess.run(["c++", "-std=c++17", str(path), "-o", str(binary)],
                   check=True, capture_output=True, text=True)
    return binary


ECHO_SOURCE = '#include <iostream>\nint main() { std::cout << std::cin.rdbuf(); }\n'
