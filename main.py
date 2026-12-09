#!/usr/bin/env python3
"""Entrypoint for Astral Age Sprint: One Minute of Star Magic.

Copies keyframes.jpg to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
and prints the destination path. Standard library only (Python 3.13 compatible).
"""

import os
import shutil


def main() -> None:
    repo_root = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(repo_root, "keyframes.jpg")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, dest)
    print(dest)


if __name__ == "__main__":
    main()
