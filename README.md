# T-Dynamos Dotfiles

Arch Linux + Sway desktop managed with [chezmoi](https://www.chezmoi.io/). Colors across the bar, terminal, launcher, lockscreen, notifications, browser, and system monitor update automatically from your active wallpaper.

![Desktop Screenshot](assets/screenshot.webp)

---

## What's Included

- **Sway:** Tiling Wayland window manager with dynamic border colors and screenshot/recording modes.
- **Waybar + Aurora Shader:** Top bar with live hardware stats, title-only music controls, instant mic-mute indicator, power profile switcher, and an optional audio-reactive aurora background (`Super + Shift + M`).
- **Apps & Tools:** Kitty, Wofi, Swaylock, SwayNC, Thunar (GTK3/4), Firefox, Chromium, btop, and MPD / ncmpcpp.
- **Wallpaper Scripts:**
  - `change-wallpaper <image>` — sets the wallpaper and re-themes everything.
  - `random-wallpaper` — fetches a random landscape/night/space wallpaper and applies the theme.
  - `update-readme [--push]` — captures a side-by-side desktop + `btop` WebP screenshot and updates this README.

---

## Setup

```bash
chezmoi init --apply T-Dynamos
```

Applying with chezmoi runs `run_onchange_before_install-packages.sh` to install required Arch packages and dependencies automatically.

---

## Keybindings

| Keybinding | Action |
|---|---|
| `Super + d` | Toggle app launcher (`wofi`) |
| `Super + Return` | Open terminal (`kitty`) |
| `Super + Backspace` | Open Firefox |
| `Super + Shift + Backspace` | Open Chromium |
| `Super + Escape` | Open file manager (`thunar`) |
| `Super + l` | Lock screen (`swaylock`) |
| `Super + c` | Close window |
| `Super + f` | Toggle fullscreen |
| `Super + Space` | Toggle floating |
| `Super + 1–9` | Switch workspace |
| `Super + Shift + 1–9` | Move window to workspace |
| `Super + Shift + s` / `Print` | Screenshot (`screen` / `window` / `region`) |
| `Super + Shift + r` | Start/stop screen recording (`[y]` Mic+Sys, `[o]` Sys, `[n]` None) |
| `Super + Shift + m` | Toggle Waybar Aurora shader (`Normal` / `Aurora`) |
| `Super + Shift + w` | Fetch random wallpaper |
| `Super + Shift + n` | Toggle notifications (`swaync`) |
| `Super + n` | Clear all notifications |
| `Super + Shift + p` | Color picker (`hyprpicker`) |
| `Super + Shift + x` | Screen magnifier (`woomer`) |
| `F4` | Mute/unmute default microphone |
| `F9` / `F10` / `F11` | Media Play/Pause, Next, Previous |
| `Super + Shift + c` | Reload Sway config |
| `Super + Shift + e` | Exit Sway |

---

## Tracked Configurations

<!-- TRACKED_CONFIGS_START -->
```
~/.config/
├── btop/
│   └── btop.conf
├── cava/
│   └── config
├── change-wallpaper/
│   ├── modules/
│   ├── __init__.py
│   ├── config.py
│   ├── palette.py
│   └── utils.py
├── chromium-material-theme/
│   └── manifest.json
├── crush/
│   └── crushrc
├── environment.d/
│   └── 10-wayland.conf
├── firefox-material/
│   ├── userChrome.css
│   └── userContent.css
├── fish/
│   ├── conf.d/
│   ├── config.fish
│   └── fish_plugins
├── gtk-3.0/
│   ├── colors.css
│   └── gtk.css
├── gtk-4.0/
│   ├── colors.css
│   └── gtk.css
├── kitty/
│   ├── colors.conf
│   ├── kitty.conf
│   ├── scroll_mark.py
│   └── search.py
├── mpd/
│   └── mpd.conf
├── ncmpcpp/
│   ├── lyrics/
│   ├── scripts/
│   ├── catalog.conf
│   ├── config
│   ├── config-art
│   ├── cover.sh
│   ├── cover_obs.sh
│   ├── default_cover.png
│   ├── README.md
│   └── visualizer.conf
├── nvim/
│   ├── colors/
│   ├── lua/
│   ├── .luarc.json
│   ├── .neoconf.json
│   ├── .stylua.toml
│   ├── init.lua
│   ├── lazy-lock.json
│   ├── LICENSE
│   ├── neovim.yml
│   ├── README.md
│   └── selene.toml
├── phylax/
│   └── style.css
├── pip/
│   └── pip.conf
├── rmpc/
│   └── config.ron
├── sway/
│   ├── scripts/
│   ├── config
│   ├── screenshot
│   ├── tablet-pad-listener
│   └── theme
├── swayimg/
│   └── init.lua
├── swaylock/
│   └── config
├── swaync/
│   ├── config.json
│   └── style.css
├── systemd/
│   └── user/
├── Thunar/
│   └── uca.xml
├── waybar/
│   ├── scripts/
│   ├── shader/
│   ├── config
│   ├── memento-mori.css
│   ├── memento-mori.json
│   ├── style.css
│   └── style.py
├── wofi/
│   ├── config
│   └── style.css
├── chromium-flags.conf
├── code-flags.conf
├── electron-flags.conf
├── kdeglobals
├── kglobalshortcutsrc
├── kwinrc
├── okularpartrc
├── okularrc
├── plasma-org.kde.plasma.desktop-appletsrc
└── plasmashellrc

~/.local/bin/
├── change-wallpaper
├── phylax
├── random-wallpaper
├── set-wallpaper
└── update-readme
```
<!-- TRACKED_CONFIGS_END -->

---

## License
MIT © [T-Dynamos](https://github.com/T-Dynamos)
