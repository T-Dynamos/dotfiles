# T-Dynamos Dotfiles

Personal dotfiles managed with [chezmoi](https://www.chezmoi.io/), featuring an integrated **Material You (Material Design 3)** dynamic theming system powered by [`materialyoucolor`](https://github.com/T-Dynamos/materialyoucolor-python).

All components—**Sway**, **Waybar**, **Kitty**, **Wofi**, **Swaylock**, **SwayNC**, **Thunar (GTK)**, **Firefox**, **Chromium**, **btop**, **ncmpcpp**, and **CAVA**—synchronize their color palettes dynamically from your active wallpaper.

---

<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/0102785b-2c19-455e-b36b-35ba9653e34b" />


## Architecture & Features

### Material You Dynamic Theming Engine
- Powered by [`materialyoucolor`](https://github.com/T-Dynamos/materialyoucolor-python) (Material Design 3 Python implementation using C++ Celebi quantization).
- Extracts dominant colors from `~/.config/wallpaper` and generates a complete Material 3 Dark scheme.
- Harmonizes semantic colors (emerald green for charging, coral red for alerts, warm peach, yellow, cyan, and violet) using `Blend.harmonize`.
- Single command `change-wallpaper` updates and hot-reloads all apps simultaneously.

### Window Manager: Sway
- Minimal, fast Wayland tiling compositor.
- Dynamic window border colors (`client.focused`, `client.unfocused`, `client.urgent`) matching the wallpaper palette.
- App launcher bound to the **Windows key (`Super`)**.

### Status Bar: Waybar & Desktop Widgets
- **Authentic Material 3 aesthetic**: Calm tonal surfaces (`surface_container`) with subtle borders (`outline_variant`) and harmonized secondary color roles (`peach` for CPU, `yellow` for temp/brightness, `purple` for RAM, `teal` for network, `secondary` for audio, `green` for power).
- **Interactive MPRIS Media Capsule**: Center-positioned media controller with dedicated clickable Previous (`󰒮`), Play/Pause (`󰐊`/`󰏤`), and Next (`󰒭`) buttons seamlessly connected into a single pill, auto-hidden when stopped.
- **Desktop Memento Mori Countdown Widget**: Centered ambient desktop widget (`layer: "bottom"`, `exclusive: false`) displaying remaining lifespan in weeks, days, and hours based on birth date (21 April 2007, 04:00 AM) and an 80-year horizon.
- **Connected Pill Capsules**:
  - **Left Cluster**: `cpu` → `custom/gpu` → `temperature` → `memory` connected seamlessly into one capsule with smooth rounded ends.
  - **Right Cluster**: `network` → `pulseaudio` → `custom/mic` → `custom/brightness` → `backlight` → `custom/power-profile` → `custom/battery` connected into one capsule.
  - **Center**: MPRIS player capsule, elevated clock pill, and coral-red `custom/recording` indicator when screen recording is active (click to stop).
- **Instant Muted Mic Indicator (`custom/mic`)**: Event-driven via `pactl subscribe`; shows `󰍭` next to the volume icon only when the default microphone is muted (click to unmute).
- **Dynamic Background Transparency**: When the active workspace has no windows, the Waybar background is completely `transparent` so your wallpaper shines through. When a window is focused, it smoothly transitions to a solid `surface` background for maximum readability.
- **3S PowerBank & Battery Telemetry**: Custom Bluetooth module reporting power draw (W) and energy used (Wh) with state-aware charging accents.
- **Interactive Network Manager**: Click or right-click the Wi-Fi icon to launch `networkmanager_dmenu` for scanning and connecting to networks in a Material 3 popover.
- **Battery Charge Behaviour Control (`custom/battery`)**: Click the battery indicator to cycle `/sys/class/power_supply/BAT0/charge_behaviour` through `auto`, `inhibit-charge`, and `force-discharge` with desktop notifications, 1-second updates, and a hover tooltip showing the active mode.

### Terminal: Kitty
- Automatically includes `colors.conf` generated from the wallpaper.
- Deep dark `surface` background (`#180B01` / `#0A0D1B`), high-contrast `on_surface` text, primary accent cursor and active tabs, plus 16 harmonized ANSI terminal colors.
- Hot-reloads live on wallpaper change via `SIGUSR1`.

### App Launcher: Wofi
- Clean, centered Material 3 search card with rounded corners (`20px`), floating pill input, and primary selection highlights.
- Completely transparent window backdrop eliminating compositor corner clipping artifacts.
- Press **Windows key (`Super`)** or **`Mod4+d`** to toggle.

### Screen Locker: Swaylock
- Dynamic Material 3 lock screen matching the active wallpaper (`~/.config/swaylock/config`).
- Features a semi-transparent surface ring with primary accent keypress feedback, error backspace indicators, and wallpaper scaling.
- Lock instantly with **`Super + l`**.

### Notification Center: SwayNC
- Dynamic Material 3 Notification Center and OSD widget styling (`~/.config/swaync/style.css`).
- Floating notification cards, pill action buttons, and control center sliders harmonized to wallpaper palette.
- Hot-reloads live via `swaync-client -R -rs`.
- Toggle control center with **`Super + Shift + n`**.

### File Manager & GTK: Thunar
- Full Material 3 dark styling across GTK 3 & GTK 4 apps (`~/.config/gtk-3.0/` and `~/.config/gtk-4.0/`).
- Seamless Thunar custom styling: tonal sidebar pane, rounded pill search and pathbar chips, and refined popover menus.

### Browsers: Firefox & Chromium
- **Firefox**: Custom `userChrome.css` and `userContent.css` matching the active Material You dark theme across navigation toolbar, pill URL bar, context menus, and custom home page (`about:home` / `about:newtab`).
- **Chromium**: Native Wayland execution via `chromium-flags.conf` with PipeWire WebRTC screen sharing, touch gesture navigation, and dynamic Material 3 theme extension (`~/.config/chromium-material-theme/`) with matching wallpaper NTP background.
- Colors auto-regenerated upon wallpaper change.

### System Monitor: btop
- Dedicated dynamic theme file (`~/.config/btop/themes/material-you.theme`) generated from active wallpaper.
- Harmonized graph gradients (CPU, temperature, memory free/cached/used, network up/down) and tonal box outlines matching the system palette.

### Music Player: ncmpcpp
- Complete Material You color synchronization across main playlist, visualizer, catalog, and album art views (`config`, `config-art`, `catalog.conf`, `visualizer.conf`).
- Dynamic visualizer gradient spectrum mapped to vibrant tonal accents with full-screen mode and Material 3 slider styling.

### Audio Visualizer: CAVA
- Dynamic 8-stop vertical gradient (`~/.config/cava/themes/material-you` and `~/.config/cava/config`) generated from active wallpaper palette.
- High-performance 60 FPS PipeWire audio capture with Monstercat wave smoothing.
- Real-time theme reloading (`live-config = 1`).

---

## Installation & Setup

### 1. Install All Dependencies (Single Command)

Run this single command on Arch Linux to install all necessary system packages, Sway environment dependencies, and Python libraries:

```bash
sudo pacman -S --needed --noconfirm chezmoi sway swaybg swaylock swaync waybar kitty wofi thunar tumbler ffmpegthumbnailer webp-pixbuf-loader libgepub gvfs-mtp firefox grim slurp jq wl-clipboard wf-recorder hyprpicker brightnessctl pamixer playerctl libpulse networkmanager networkmanager-dmenu bluez bluez-utils lxqt-policykit xdg-desktop-portal xdg-desktop-portal-wlr python python-pip ttf-jetbrains-mono-nerd && pip install --break-system-packages materialyoucolor pillow
```

*Optional AUR packages:*
```bash
yay -S woomer-sway   # Screen magnifier bound to Super + Shift + x
```

### 2. Apply with Chezmoi

```bash
chezmoi init --apply T-Dynamos
```

Applying with Chezmoi automatically runs `run_onchange_before_install-packages.sh` to install any missing Arch packages (including `sway`, `waybar`, `kitty`, `fish`, `ollama-vulkan`, `go`, etc.), `materialyoucolor`, and `charmbracelet/crush`, and configures `/etc/udev/rules.d/99-battery-charge-behaviour.rules` (via `sudo`) so the `wheel` group can write to `/sys/class/power_supply/BAT0/charge_behaviour`.

---

## Wallpaper & Theme Manager (`change-wallpaper`)

The included utility `change-wallpaper` (also available as `set-wallpaper`) handles full system synchronization.

### Usage

```bash
# 1. Change wallpaper and re-theme Sway, Waybar, Kitty, Wofi, and Firefox:
change-wallpaper ~/Pictures/wallpaper.png

# 2. Re-apply / refresh theme using current wallpaper (~/.config/wallpaper):
change-wallpaper

# 3. Use an alternate Material 3 scheme variant (tonal-spot, vibrant, fruit-salad, rainbow):
change-wallpaper --scheme tonal-spot

# 4. Background watcher mode (automatically re-themes when ~/.config/wallpaper is updated):
change-wallpaper --watch
```

---

## Keybindings (Sway)

| Keybinding | Action |
|---|---|
| `Super` (tap) / `Super + d` | Toggle **Wofi** App Launcher |
| `Super + Return` | Open **Kitty** Terminal |
| `Super + Backspace` | Open **Firefox** Browser |
| `Super + Shift + Backspace` | Open **Chromium** Browser |
| `Super + Escape` | Open **Thunar** File Manager |
| `Super + l` | Lock Screen with **Swaylock** |
| `Super + c` | Close focused window |
| `Super + f` | Toggle Fullscreen |
| `Super + Space` | Toggle Floating window |
| `Super + Shift + n` | Toggle **SwayNC** Notification Center |
| `Super + Shift + p` | Pick color on screen (**Hyprpicker**) |
| `Super + 1-9` | Switch to Workspace 1-9 |
| `Super + Shift + 1-9` | Move container to Workspace 1-9 |
| `Super + Shift + s` / `Print` | Screenshot menu (`screen` / `window` / `region`) |
| `Super + Shift + r` | Start/stop screen recording (`gpu-screen-recorder`: `[y]` Mic+Sys, `[o]` Sys, `[n]` None) |
| `F4` (`XF86AudioMicMute`) | Toggle default microphone mute |
| `F9` / `F10` / `F11` (ThinkPad keys) | Media Play/Pause (`F9`), Next (`F10`), Previous (`F11`) via `playerctl` |
| `Super + Shift + x` | Screen magnifier (**Woomer**) |
| `Super + Shift + c` | Reload Sway configuration |
| `Super + Shift + e` | Exit Sway session |

---

## Local AI Coding Stack (`llama.cpp` + `Crush`)

Local LLM coding setup powered by **`llama.cpp`** and [**Charmbracelet Crush**](https://github.com/charmbracelet/crush). The GGUF files live on `/run/media/tdynamos/Primary/AIModels/`.

### Configured Files
* **Crush Config:** `~/.config/crush/crushrc` (`private_dot_config/crush/crushrc`)
  * Connects to `http://localhost:8080/v1` with `--discover-models true`.
  * Discovers models exposed by the llama.cpp server. No model entries need to be maintained in Crush.
  * Grants full built-in tool auto-approval (`permissions allow ...`) and unblocks default bash restrictions (`permissions unblock ...`).
  * Use Crush's model picker (`Ctrl+M`) to select among the discovered models.

### Changing Models
Start llama.cpp in router mode and point it at the GGUF directory:
   ```bash
   llama-server \
     --models-dir /run/media/tdynamos/Primary/AIModels \
     --models-max 1 \
     -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 32768 --port 8080
   ```
The router lists GGUFs from that directory and loads the selected model on demand. Restart Crush after changing the directory contents so it refreshes its discovered model list.

Apply the Crush config:
   ```bash
   chezmoi apply ~/.config/crush/crushrc
   ```

### Changing the Context Window
Change `-c` in the router command above; that value applies to each model it loads. Restart the server after changing it.

### Useful Crush Commands & Shortcuts
* **Run Crush:** `crush` *(or `crush -yy` for sysadmin mode across future MCP tools too)*
* **Switch model:** `Ctrl+M` inside TUI
* **Toggle thinking:** `Ctrl+P` → `Enable/Disable Thinking Mode`
* **Expand/collapse thinking blocks:** Click the thinking header, or press `Tab` (focus chat) → `Space`
* **Delete all sessions in current project:**
  ```bash
  crush session list --json | jq -r '.[].id' | xargs -r -n1 crush session delete
  # or wipe the project's local Crush state completely:
  rm -rf .crush
  ```

### Syncing Changes to Chezmoi & GitHub
After editing any file under `~/.local/share/chezmoi/`:
```bash
chezmoi apply
git -C ~/.local/share/chezmoi add -A
git -C ~/.local/share/chezmoi commit -m "chore: update crush/ollama config"
git -C ~/.local/share/chezmoi push origin master
```

---

## Tracked Configurations

```
~/.config/
├── sway/
│   ├── config
│   ├── screenshot           # Grim + Slurp screenshot handler
│   └── theme                # Dynamic Material 3 border colors
├── swaylock/
│   └── config               # Dynamic Material 3 lockscreen
├── swaync/
│   ├── config.json
│   └── style.css            # Dynamic Notification Center theme
├── waybar/
│   ├── config
│   ├── style.py             # Material You stylesheet generator
│   ├── style.css            # Dynamic Waybar stylesheet
│   └── scripts/
│       ├── battery-charge-behaviour.py  # Battery status & charge_behaviour mode cycler
│       └── powerbank.py                 # 3S PowerBank telemetry monitor
├── gtk-3.0/
│   ├── gtk.css              # Dynamic Thunar & GTK3 theming
│   └── colors.css
├── gtk-4.0/
│   ├── gtk.css              # Dynamic GTK4 theming
│   └── colors.css
├── kitty/
│   ├── kitty.conf
│   └── colors.conf          # Dynamic terminal colors
├── wofi/
│   ├── config
│   └── style.css            # Dynamic launcher styling
├── btop/
│   ├── btop.conf            # Dynamic system monitor configuration
│   └── themes/
│       └── material-you.theme # Generated Material You btop theme
├── ncmpcpp/
│   ├── config               # Dynamic MPD client theme & styling
│   ├── config-art           # Album art layout configuration
│   ├── catalog.conf
│   └── visualizer.conf
├── cava/
│   ├── config               # PipeWire 60 FPS visualizer configuration
│   └── themes/
│       └── material-you     # Generated 8-stop Material You spectral theme
├── chromium-flags.conf      # Wayland & theme launch flags
├── chromium-material-theme/ # Dynamic Material You extension
├── crush/
│   └── crushrc              # Crush AI agent config (Ollama + full permissions)
├── environment.d/
│   ├── 10-wayland.conf      # Native Wayland toolkit environment variables
│   └── 20-ollama.conf       # Ollama Vulkan iGPU + 128K context environment
├── fish/
│   └── conf.d/
│       └── ollama.fish      # Fish exports for Ollama Vulkan & context
├── pip/
│   └── pip.conf             # Global Python package settings
└── wallpaper                # Active wallpaper image

~/.local/bin/
├── change-wallpaper         # Theme sync script
└── set-wallpaper -> change-wallpaper
```

---

## License
MIT © [T-Dynamos](https://github.com/T-Dynamos)
