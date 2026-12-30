#!/usr/bin/env python3
"""
Waybar Material You dynamic theme generator.
Extracts Material 3 colors from active wallpaper using materialyoucolor.
Follows clean Material Design 3 tonal hierarchy with connected pill clusters.
"""

from pathlib import Path
import os
import subprocess

from materialyoucolor.quantize import ImageQuantizeCelebi
from materialyoucolor.score.score import Score
from materialyoucolor.hct import Hct
from materialyoucolor.scheme.scheme_expressive import SchemeExpressive
from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors
from materialyoucolor.blend.blend import Blend
from materialyoucolor.utils.color_utils import hex_from_argb

WALLPAPER_PATH = Path.home() / ".config" / "wallpaper"
STYLE_CSS_PATH = Path.home() / ".config" / "waybar" / "style.css"


def generate_palette(image_path=WALLPAPER_PATH, is_dark=True):
    seed = None
    if Path(image_path).exists():
        try:
            colors = ImageQuantizeCelebi(str(image_path), 5, 128)
            ranked = Score.score(colors)
            if ranked:
                seed = ranked[0]
        except Exception as e:
            print(f"Warning: Failed to extract colors from {image_path}: {e}")

    # Fallback to default Material seed color if extraction fails or file missing
    if seed is None:
        seed = 0xFF6750A4

    scheme = SchemeExpressive(Hct.from_int(seed), is_dark, 0.0)
    mdc = MaterialDynamicColors()

    def get_c(name):
        return getattr(mdc, name).get_hex(scheme)[:7]

    def harm_tone(color_int, tone):
        h = Hct.from_int(Blend.harmonize(color_int, seed))
        h.tone = tone
        return hex_from_argb(h.to_int())[:7]

    return {
        "surface": get_c("surface"),
        "surface_container": get_c("surfaceContainer"),
        "surface_container_high": get_c("surfaceContainerHigh"),
        "surface_container_lowest": get_c("surfaceContainerLowest"),
        "on_surface": get_c("onSurface"),
        "on_surface_variant": get_c("onSurfaceVariant"),
        "outline": get_c("outline"),
        "outline_variant": get_c("outlineVariant"),
        "primary": get_c("primary"),
        "on_primary": get_c("onPrimary"),
        "primary_container": get_c("primaryContainer"),
        "on_primary_container": get_c("onPrimaryContainer"),
        "secondary": get_c("secondary"),
        "on_secondary": get_c("onSecondary"),
        "secondary_container": get_c("secondaryContainer"),
        "on_secondary_container": get_c("onSecondaryContainer"),
        "tertiary": get_c("tertiary"),
        "on_tertiary": get_c("onTertiary"),
        "tertiary_container": get_c("tertiaryContainer"),
        "on_tertiary_container": get_c("onTertiaryContainer"),
        "error": get_c("error"),
        "on_error": get_c("onError"),
        "error_container": get_c("errorContainer"),
        "on_error_container": get_c("onErrorContainer"),
        "green": harm_tone(0xFF4CAF50, 80),
        "green_dark": harm_tone(0xFF4CAF50, 20),
        "yellow": harm_tone(0xFFFFEB3B, 80),
        "yellow_dark": harm_tone(0xFFFFEB3B, 20),
        "teal": harm_tone(0xFF00BCD4, 80),
        "teal_dark": harm_tone(0xFF00BCD4, 20),
        "purple": harm_tone(0xFFAB47BC, 80),
        "purple_dark": harm_tone(0xFFAB47BC, 20),
        "peach": harm_tone(0xFFFF8A65, 80),
        "peach_dark": harm_tone(0xFFFF8A65, 20),
    }


def generate_waybar_css(pal):
    return f"""* {{
  border: none;
  border-radius: 0;
  min-height: 0;
  font-family: Material Design Icons, JetBrainsMono Nerd Font;
  font-size: 13px;
}}

window#waybar {{
  background-color: transparent;
  transition-property: background-color;
  transition-duration: 0.25s;
}}

/* Completely transparent when no window is on the workspace */
window#waybar.empty {{
  background-color: transparent;
}}

window#waybar.hidden {{
  opacity: 0.5;
}}

#window {{
  background: transparent;
  padding: 0;
  margin: 0;
  border: none;
}}

/* ==========================================================
   LEFT MODULE CLUSTER (Clean Material 3 Container)
   group/hardware: cpu -> custom/gpu -> custom/temperature -> memory
   ========================================================== */
#hardware {{
  background-color: {pal["surface_container"]};
  border: 1px solid {pal["outline_variant"]};
  border-left: none;
  border-radius: 0 12px 12px 0;
  margin: 10px 4px 10px 0;
  padding: 4px 8px;
}}

#hardware * {{
  background: transparent;
  border: none;
  margin: 0;
  padding: 0;
  color: {pal["on_surface"]};
  font-weight: 500;
}}

#hardware #cpu {{
  padding-left: 8px;
  padding-right: 9px;
}}

#hardware #custom-gpu {{
  padding-left: 9px;
  padding-right: 9px;
}}

#hardware #custom-temperature,
#hardware #temperature {{
  padding-left: 9px;
  padding-right: 9px;
}}

#hardware #custom-temperature.warning {{
  color: {pal["peach"]};
}}

#hardware #custom-temperature.critical {{
  color: #FF4D4D;
}}

#hardware #memory {{
  padding-left: 9px;
  padding-right: 8px;
}}

/* ==========================================================
   WORKSPACES (Clean Material 3 Pill Buttons)
   ========================================================== */
#workspaces {{
  background-color: transparent;
  margin: 6px 2px;
}}

#workspaces button {{
  all: initial;
  min-width: 0;
  padding: 4px 17px;
  margin: 2px 3px;
  border-radius: 10px;
  background-color: {pal["surface_container"]};
  color: {pal["on_surface_variant"]};
  border: 1px solid {pal["outline_variant"]};
  transition: all 0.2s ease;
}}

#workspaces button:hover {{
  color: {pal["primary"]};
  background-color: {pal["surface_container_high"]};
  border-color: {pal["primary"]};
}}

#workspaces button.focused,
#workspaces button.visible {{
  color: {pal["surface"]};
  background-color: {pal["primary"]};
  border-color: {pal["primary"]};
  font-weight: bold;
}}

#workspaces button.focused:hover,
#workspaces button.visible:hover {{
  color: {pal["surface"]};
  background-color: {pal["primary"]};
  border-color: {pal["primary"]};
  opacity: 0.9;
}}

#workspaces button.urgent {{
  color: {pal["on_error"]};
  background-color: {pal["error"]};
  border-color: {pal["error"]};
}}

/* ==========================================================
   CENTER (Clock, Mode & MPRIS Capsule)
   ========================================================== */
#clock,
#custom-clock {{
  margin: 10px 4px;
  padding: 4px 17px;
  color: {pal["on_surface"]};
  border-radius: 12px;
  background-color: {pal["surface_container_high"]};
  border: 1px solid {pal["outline_variant"]};
  font-weight: 600;
}}

#custom-player-prev,
#custom-player-next,
#custom-player {{
  background: transparent;
  padding: 0;
  margin: 0;
  border: none;
}}

#custom-player-prev.active {{
  margin: 10px 0 10px 4px;
  padding: 4px 8px 4px 12px;
  border-radius: 12px 0 0 12px;
  background-color: {pal["surface_container"]};
  color: {pal["on_surface"]};
  border: 1px solid {pal["outline_variant"]};
  border-right: none;
  font-weight: 500;
  transition: all 0.2s ease;
}}

#custom-player-prev.active:hover {{
  background-color: {pal["surface_container_high"]};
  color: {pal["primary"]};
}}

#custom-player.playing,
#custom-player.paused {{
  margin: 10px 0;
  padding: 4px 10px;
  border-radius: 0;
  background-color: {pal["surface_container"]};
  color: {pal["on_surface"]};
  border-top: 1px solid {pal["outline_variant"]};
  border-bottom: 1px solid {pal["outline_variant"]};
  border-left: none;
  border-right: none;
  font-weight: 500;
  transition: all 0.2s ease;
}}

#custom-player.playing {{
  color: {pal["on_surface"]};
}}

#custom-player.paused {{
  color: {pal["on_surface_variant"]};
}}

#custom-player-next.active {{
  margin: 10px 4px 10px 0;
  padding: 4px 12px 4px 8px;
  border-radius: 0 12px 12px 0;
  background-color: {pal["surface_container"]};
  color: {pal["on_surface"]};
  border: 1px solid {pal["outline_variant"]};
  border-left: none;
  font-weight: 500;
  transition: all 0.2s ease;
}}

#custom-player-next.active:hover {{
  background-color: {pal["surface_container_high"]};
  color: {pal["primary"]};
}}

#mode,
#custom-recording {{
  border-radius: 10px;
  margin: 10px 4px;
  padding: 4px 12px;
  color: {pal["on_error_container"]};
  background-color: {pal["surface_container"]};
  border: 1px solid {pal["error"]};
  font-weight: 600;
}}

#custom-recording.empty {{
  padding: 0;
  margin: 0;
  border: none;
}}

/* ==========================================================
   RIGHT MODULE CLUSTER (Clean Material 3 Container)
   group/quicklinks: network#name -> network -> pulseaudio
   -> custom-brightness -> backlight -> custom-battery-time
   -> power-profiles-daemon -> battery
   ========================================================== */
#quicklinks {{
  background-color: {pal["surface_container"]};
  border: 1px solid {pal["outline_variant"]};
  border-right: none;
  border-radius: 12px 0 0 12px;
  margin: 10px 0 10px 4px;
  padding: 4px 8px;
}}

#quicklinks * {{
  background: transparent;
  border: none;
  margin: 0;
  padding: 0;
  color: {pal["on_surface"]};
  font-weight: 500;
}}

#quicklinks #network.name {{
  padding-left: 8px;
  padding-right: 6px;
}}

#quicklinks #network:not(.name) {{
  padding-left: 6px;
  padding-right: 9px;
}}

#quicklinks #network.disconnected,
#quicklinks #network.ethernet {{
  padding-left: 8px;
  padding-right: 9px;
}}

#quicklinks #pulseaudio {{
  padding-left: 9px;
  padding-right: 9px;
}}

#quicklinks #custom-mic {{
  padding-left: 4px;
  padding-right: 9px;
  color: {pal["error"]};
}}

#quicklinks #custom-mic.empty {{
  padding: 0;
  margin: 0;
}}

#quicklinks #custom-brightness {{
  padding: 0 9px;
}}

#quicklinks #custom-brightness.empty {{
  padding: 0;
  margin: 0;
}}

#quicklinks #backlight {{
  padding-left: 9px;
  padding-right: 9px;
}}

#quicklinks #custom-power-profile {{
  padding-left: 9px;
  padding-right: 10px;
  font-weight: 500;
}}

#quicklinks #battery,
#quicklinks #custom-battery {{
  padding-left: 9px;
  padding-right: 8px;
}}

#quicklinks #custom-power-profile.ultra-performance {{
  color: #FF4D4D;
}}

#quicklinks #custom-power-profile.performance {{
  color: {pal["peach"]};
}}

#quicklinks #custom-power-profile.balanced {{
  color: {pal["teal"]};
}}

#quicklinks #custom-power-profile.power-saver {{
  color: {pal["green"]};
}}

#quicklinks #custom-power-profile.ultra-saver {{
  color: #2DD4BF;
}}

#quicklinks #battery.charging,
#quicklinks #battery.plugged,
#quicklinks #custom-battery.charging,
#quicklinks #custom-battery.plugged {{
  color: {pal["green"]};
}}

#tray {{
  margin: 10px 4px;
  padding: 2px 10px;
  border-radius: 10px;
  background-color: {pal["surface_container"]};
  border: 1px solid {pal["outline_variant"]};
}}

/* Status States for Connected Modules */
#custom-battery-time.charging,
#custom-powerbank.charging {{
  color: {pal["green"]};
}}

#custom-powerbank.idle {{
  color: {pal["on_surface_variant"]};
}}

/* Power Profiles Daemon */
#power-profiles-daemon.performance {{
  color: {pal["peach"]};
}}

#power-profiles-daemon.balanced {{
  color: {pal["teal"]};
}}

#power-profiles-daemon.power-saver {{
  color: {pal["green"]};
}}

/* Tooltips */
tooltip {{
  border-radius: 12px;
  padding: 6px 10px;
  background-color: {pal["surface_container_high"]};
  border: 1px solid {pal["outline_variant"]};
}}

tooltip decoration {{
  border-radius: 12px;
}}

tooltip label {{
  padding: 2px 4px;
  background-color: transparent;
  color: {pal["on_surface"]};
}}
"""


def main():
    pal = generate_palette(WALLPAPER_PATH, is_dark=True)
    css = generate_waybar_css(pal)
    STYLE_CSS_PATH.write_text(css)
    print(f"Waybar CSS written to {STYLE_CSS_PATH}")
    subprocess.run(["pkill", "-SIGUSR2", "waybar"], stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
