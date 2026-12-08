"""make.fun program/v1 entrypoint for Astral Age Sprint: One Minute of Star Magic.

Copies the pre-rendered official 1004x886 keyframes contact sheet (`keyframes.jpg`)
into $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png) using standard
library only, and prints the output path.
"""

import os
import shutil


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    sheet_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
    if not os.path.isfile(sheet_path):
        raise FileNotFoundError(f"Missing keyframes sheet: {sheet_path}")
    shutil.copyfile(sheet_path, out_path)
    print(out_path)


if __name__ == "__main__":
    main()
