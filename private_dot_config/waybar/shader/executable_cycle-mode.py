#!/usr/bin/env python3
from pathlib import Path
import re
import subprocess

SHADER_DIR = Path.home() / ".config" / "waybar" / "shader"
MODE_FILE = SHADER_DIR / "mode"
COLORS_FILE = SHADER_DIR / "colors.conf"
STYLE_CSS = Path.home() / ".config" / "waybar" / "style.css"


def main():
    curr = MODE_FILE.read_text().strip() if MODE_FILE.is_file() else "1"
    nxt = 1 if curr == "0" else 0
    MODE_FILE.write_text(f"{nxt}\n")

    surface = "#050F1A"
    if COLORS_FILE.is_file():
        for line in COLORS_FILE.read_text().splitlines():
            if line.startswith("surface="):
                surface = line.split("=", 1)[1].strip() or surface
                break

    bg = surface if nxt == 0 else "transparent"
    label = "Normal (Solid / Empty Transparent)" if nxt == 0 else "Refractive Aurora"

    if STYLE_CSS.is_file():
        txt = STYLE_CSS.read_text()
        txt = re.sub(
            r"(window#waybar\s*\{\s*background-color:\s*)([^;]+)(;)",
            rf"\g<1>{bg}\3",
            txt,
            count=1,
        )
        STYLE_CSS.write_text(txt)

    subprocess.run(["pkill", "-USR2", "-x", "waybar"], stderr=subprocess.DEVNULL, check=False)
    subprocess.run(["pkill", "-USR2", "-x", "bar-shader"], stderr=subprocess.DEVNULL, check=False)
    subprocess.run(
        ["notify-send", "-a", "Bar Shader", "-t", "1800", "Waybar Shader", f"Mode: {label}"],
        stderr=subprocess.DEVNULL,
        check=False,
    )


if __name__ == "__main__":
    main()
