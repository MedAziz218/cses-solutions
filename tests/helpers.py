"""Portable executable fixtures for the offline integration checks."""

import os
from pathlib import Path
import subprocess


EXE_SUFFIX = ".exe" if os.name == "nt" else ""


def compile_program(folder, name, source):
    path = Path(folder) / (name + ".cpp")
    path.write_text(source)
    binary = path.with_suffix(EXE_SUFFIX)
    subprocess.run(["c++", "-std=c++17", str(path), "-o", str(binary)],
                   check=True, capture_output=True, text=True)
    return binary


ECHO_SOURCE = '#include <iostream>\nint main() { std::cout << std::cin.rdbuf(); }\n'
