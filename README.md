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

Applying with chezmoi runs `run_onchange_before_install-packages.sh` to install required Arch packages and dependencies automatically (including `ryzen_smu-dkms-git`, `RyzenAdj`, and passwordless sudo setup on AMD systems).

### RyzenAdj (AMD Power Profiles)

The Waybar power profile switcher cycles through five modes:

| Mode | Behaviour |
|---|---|
| `ultra-saver` | `power-saver` + CPU boost off + `ryzenadj` (`6W` STAPM / `8W` fast / `6W` slow / `60°C` core / `38°C` skin) |
| `power-saver` | Stock `powerprofilesctl` `power-saver` |
| `balanced` | Stock `powerprofilesctl` `balanced` |
| `performance` | Stock `powerprofilesctl` `performance` |
| `ultra-performance` | `performance` + CPU boost on + `ryzenadj` (`40W` STAPM / `40W` fast / `35W` slow / `90°C` core / `48°C` skin) + background watchdog |

All power profile, thermal, and RyzenAdj watchdog logic lives in a single script: `~/.config/waybar/scripts/hw-power.py` (`power`, `temp`, `cycle`, `monitor`).

- **SMU-safe design (prevents `amdgpu` hangs):** `power` and `temp` **never** call `ryzenadj -i`; they read live values from `sysfs`/`hwmon` and read limits / Body (`STT APU`) temp strictly from the passive cache (`~/.cache/ryzenadj-status.json`) updated on profile switches and slow watchdog polls. All `ryzenadj` calls are serialized with an exclusive `flock` (`~/.cache/ryzenadj-smu.lock`).
- **Rapid-switch safe:** `cycle` holds `~/.cache/ryzenadj-cycle.lock`, increments a generation counter (`~/.cache/ryzenadj-gen`), and cleanly stops any previous watchdog (waiting up to `1s`). A sleeping watchdog checks the generation ID before and after every delay so it can never reapply stale limits after you switch away.
- **Stock limit snapshot/restore:** Entering `ultra-saver` or `ultra-performance` from a normal profile snapshots current limits once to `~/.cache/ryzenadj-stock.json` and restores them when switching back.
- **Background watchdog (`hw-power.py monitor`):** Runs only while `ultra-performance` is active (single-instance PID file at `~/.cache/ryzenadj-monitor.pid`). It polls `ryzenadj -i` every `20s` (non-blocking); if the EC overwrites any limit, it sends an auto-expiring (`4s` / `6s` critical), transient, replace-in-place `notify-send` alert with icons, waits `3s`, re-verifies generation/profile, reapplies the limits, and confirms via notification. Cooldown (`20s`) and exponential backoff (up to `60s`) prevent tight loops.
- **Live hover tooltips & styling:**
  - `hw-power.py power` shows the active profile, CPU boost state, limit status (`✔ Applied` / `⚠ Overwritten` with an `overwritten` CSS class), cached STAPM/Fast/Slow PPT and Core/Skin temps, watchdog status, and battery ETA.
  - `hw-power.py temp` dynamically discovers `hwmon` sensors and shows thermal/throttle status driven by Body/Skin (`STT APU`) headroom, plus CPU (`Tctl`), GPU, APU PPT power, NVMe, Wi-Fi, fan RPM, and cached limits (`warning` / `critical` CSS classes).
  - `style.py` includes `#quicklinks #custom-power-profile.ultra-saver` (`#2DD4BF`).

If setting up manually on an AMD laptop:

```bash
# 1. Install dependencies & ryzen_smu kernel module
sudo pacman -S --needed cmake pciutils dkms linux-headers
yay -S --needed ryzen_smu-dkms-git
echo ryzen_smu | sudo tee /etc/modules-load.d/ryzen_smu.conf
sudo modprobe ryzen_smu

# 2. Build and install RyzenAdj to a root-owned path
git clone https://github.com/FlyGoat/RyzenAdj.git
cmake -S RyzenAdj -B RyzenAdj/build -DCMAKE_BUILD_TYPE=Release
cmake --build RyzenAdj/build -j"$(nproc)"
sudo install -o root -g root -m 0755 RyzenAdj/build/ryzenadj /usr/local/bin/ryzenadj

# 3. Allow passwordless sudo strictly for /usr/local/bin/ryzenadj
echo "$USER ALL=(root) NOPASSWD: /usr/local/bin/ryzenadj" | sudo tee /etc/sudoers.d/ryzenadj
sudo chmod 0440 /etc/sudoers.d/ryzenadj
sudo visudo -cf /etc/sudoers.d/ryzenadj

# 4. Verify
sudo -n /usr/local/bin/ryzenadj -i
```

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
