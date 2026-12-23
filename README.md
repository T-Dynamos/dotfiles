# T-Dynamos Dotfiles

Personal dotfiles managed with [chezmoi](https://www.chezmoi.io/), featuring an integrated **Material You (Material Design 3)** dynamic theming system powered by [`materialyoucolor`](https://github.com/T-Dynamos/materialyoucolor-python).

All components—**Sway**, **Waybar**, **Kitty**, **Wofi**, **Swaylock**, **SwayNC**, **Thunar (GTK)**, **Firefox**, **Chromium**, **btop**, **ncmpcpp**, and **CAVA**—synchronize their color palettes dynamically from your active wallpaper.

---

![Desktop Screenshot](assets/screenshot.png)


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

<!-- TRACKED_CONFIGS_START -->
```
~/.config/
├── btop/
│   ├── themes/
│   │   └── material-you.theme
│   ├── btop.conf
│   └── btop.log
├── cava/
│   ├── themes/
│   │   └── material-you
│   └── config
├── change-wallpaper/
│   ├── modules/
│   │   ├── __init__.py
│   │   ├── btop.py
│   │   ├── cava.py
│   │   ├── chromium.py
│   │   ├── firefox.py
│   │   ├── gtk.py
│   │   ├── kitty.py
│   │   ├── ncmpcpp.py
│   │   ├── neovim.py
│   │   ├── phylax.py
│   │   ├── sway.py
│   │   ├── swaylock.py
│   │   ├── swaync.py
│   │   ├── waybar.py
│   │   └── wofi.py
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
│   ├── completions/
│   │   ├── fisher.fish
│   │   └── tide.fish
│   ├── conf.d/
│   │   ├── _tide_init.fish
│   │   ├── rustup.fish
│   │   └── wayland.fish
│   ├── functions/
│   │   ├── tide/
│   │   │   └── configure/
│   │   │       ├── choices/
│   │   │       │   ├── all/
│   │   │       │   │   ├── finish.fish
│   │   │       │   │   ├── icons.fish
│   │   │       │   │   ├── prompt_colors.fish
│   │   │       │   │   ├── prompt_connection.fish
│   │   │       │   │   ├── prompt_connection_andor_frame_color.fish
│   │   │       │   │   ├── prompt_spacing.fish
│   │   │       │   │   ├── show_time.fish
│   │   │       │   │   ├── style.fish
│   │   │       │   │   └── transient.fish
│   │   │       │   ├── classic/
│   │   │       │   │   ├── classic_prompt_color.fish
│   │   │       │   │   └── classic_prompt_separators.fish
│   │   │       │   ├── lean/
│   │   │       │   │   └── lean_prompt_height.fish
│   │   │       │   ├── powerline/
│   │   │       │   │   ├── powerline_prompt_heads.fish
│   │   │       │   │   ├── powerline_prompt_style.fish
│   │   │       │   │   ├── powerline_prompt_tails.fish
│   │   │       │   │   └── powerline_right_prompt_frame.fish
│   │   │       │   └── rainbow/
│   │   │       │       └── rainbow_prompt_separators.fish
│   │   │       ├── configs/
│   │   │       │   ├── classic.fish
│   │   │       │   ├── classic_16color.fish
│   │   │       │   ├── lean.fish
│   │   │       │   ├── lean_16color.fish
│   │   │       │   ├── rainbow.fish
│   │   │       │   └── rainbow_16color.fish
│   │   │       ├── functions/
│   │   │       │   ├── _fake_tide_cache_variables.fish
│   │   │       │   ├── _fake_tide_item_character.fish
│   │   │       │   ├── _fake_tide_item_cmd_duration.fish
│   │   │       │   ├── _fake_tide_item_git.fish
│   │   │       │   ├── _fake_tide_item_newline.fish
│   │   │       │   ├── _fake_tide_item_os.fish
│   │   │       │   ├── _fake_tide_item_time.fish
│   │   │       │   ├── _fake_tide_print_item.fish
│   │   │       │   ├── _fake_tide_prompt.fish
│   │   │       │   └── _fake_tide_pwd.fish
│   │   │       └── icons.fish
│   │   ├── _tide_1_line_prompt.fish
│   │   ├── _tide_2_line_prompt.fish
│   │   ├── _tide_cache_variables.fish
│   │   ├── _tide_detect_os.fish
│   │   ├── _tide_find_and_remove.fish
│   │   ├── _tide_fish_colorize.fish
│   │   ├── _tide_item_aws.fish
│   │   ├── _tide_item_character.fish
│   │   ├── _tide_item_cmd_duration.fish
│   │   ├── _tide_item_context.fish
│   │   ├── _tide_item_crystal.fish
│   │   ├── _tide_item_direnv.fish
│   │   ├── _tide_item_distrobox.fish
│   │   ├── _tide_item_docker.fish
│   │   ├── _tide_item_elixir.fish
│   │   ├── _tide_item_gcloud.fish
│   │   ├── _tide_item_git.fish
│   │   ├── _tide_item_go.fish
│   │   ├── _tide_item_java.fish
│   │   ├── _tide_item_jobs.fish
│   │   ├── _tide_item_kubectl.fish
│   │   ├── _tide_item_nix_shell.fish
│   │   ├── _tide_item_node.fish
│   │   ├── _tide_item_os.fish
│   │   ├── _tide_item_php.fish
│   │   ├── _tide_item_private_mode.fish
│   │   ├── _tide_item_pulumi.fish
│   │   ├── _tide_item_python.fish
│   │   ├── _tide_item_ruby.fish
│   │   ├── _tide_item_rustc.fish
│   │   ├── _tide_item_shlvl.fish
│   │   ├── _tide_item_status.fish
│   │   ├── _tide_item_terraform.fish
│   │   ├── _tide_item_time.fish
│   │   ├── _tide_item_toolbox.fish
│   │   ├── _tide_item_vi_mode.fish
│   │   ├── _tide_item_zig.fish
│   │   ├── _tide_parent_dirs.fish
│   │   ├── _tide_print_item.fish
│   │   ├── _tide_pwd.fish
│   │   ├── _tide_remove_unusable_items.fish
│   │   ├── _tide_sub_bug-report.fish
│   │   ├── _tide_sub_configure.fish
│   │   ├── _tide_sub_reload.fish
│   │   ├── fish_mode_prompt.fish
│   │   ├── fish_prompt.fish
│   │   ├── fisher.fish
│   │   └── tide.fish
│   ├── config.fish
│   ├── fish_plugins
│   ├── fish_variables
│   ├── fishd.tmp.1cxzDa
│   ├── fishd.tmp.4iFyMp
│   ├── fishd.tmp.5quANn
│   ├── fishd.tmp.63X0Sq
│   ├── fishd.tmp.6jOwuq
│   ├── fishd.tmp.6wPeMy
│   ├── fishd.tmp.710IMu
│   ├── fishd.tmp.7dcbds
│   ├── fishd.tmp.9SHcD8
│   ├── fishd.tmp.atw19S
│   ├── fishd.tmp.buFxuG
│   ├── fishd.tmp.cIsg3p
│   ├── fishd.tmp.cqmshB
│   ├── fishd.tmp.CWsnKN
│   ├── fishd.tmp.d2d7Z2
│   ├── fishd.tmp.DUGwMJ
│   ├── fishd.tmp.FixDc3
│   ├── fishd.tmp.ftEqCy
│   ├── fishd.tmp.FZbr4u
│   ├── fishd.tmp.gdEvV6
│   ├── fishd.tmp.GktkAQ
│   ├── fishd.tmp.Gq3v4l
│   ├── fishd.tmp.GZkDg8
│   ├── fishd.tmp.h43P50
│   ├── fishd.tmp.hsDXQ1
│   ├── fishd.tmp.iOpaPC
│   ├── fishd.tmp.iXzDyp
│   ├── fishd.tmp.JjmWRV
│   ├── fishd.tmp.lNKrbl
│   ├── fishd.tmp.mJJH1O
│   ├── fishd.tmp.msWqdE
│   ├── fishd.tmp.NZ24gt
│   ├── fishd.tmp.OYsCRw
│   ├── fishd.tmp.P4ljcw
│   ├── fishd.tmp.QgsK8h
│   ├── fishd.tmp.Qu35lJ
│   ├── fishd.tmp.qWFU5f
│   ├── fishd.tmp.qYOfww
│   ├── fishd.tmp.rMyHE2
│   ├── fishd.tmp.TbYf8S
│   ├── fishd.tmp.u0v8cT
│   ├── fishd.tmp.u9UP8I
│   ├── fishd.tmp.uhn6Mk
│   ├── fishd.tmp.vCtVbO
│   ├── fishd.tmp.vIxuIt
│   ├── fishd.tmp.WXGbzG
│   ├── fishd.tmp.XAHfwS
│   ├── fishd.tmp.Xf7xv2
│   ├── fishd.tmp.XhYbni
│   ├── fishd.tmp.yGRPzA
│   ├── fishd.tmp.yWqZpb
│   ├── fishd.tmp.ziYPa6
│   └── fishd.tmp.zw7Op8
├── gtk-3.0/
│   ├── colors.css
│   └── gtk.css
├── gtk-4.0/
│   ├── colors.css
│   └── gtk.css
├── kitty/
│   ├── colors.conf
│   ├── kitty.conf
│   ├── kitty.conf.hypryou-bak
│   ├── scroll_mark.py
│   └── search.py
├── mpd/
│   ├── mpd.conf
│   ├── pid
│   └── state
├── ncmpcpp/
│   ├── lyrics/
│   │   ├── $NOT - ROADRUNNER +.txt
│   │   ├── Ace of Base - All That She Wants.txt
│   │   ├── Ace of Base - Happy Nation.txt
│   │   ├── Adele - Skyfall.txt
│   │   ├── blessed - Girl of My Dreams.txt
│   │   ├── BONES - HDMI.txt
│   │   ├── Britney Spears - ...Baby One More Time.txt
│   │   ├── CoolioL.V. - Gangsta's Paradise.txt
│   │   ├── DJ TOPOMc Rd - Phonk Bachi Bachi.txt
│   │   ├── Edward MayaVika Jigulina - Stereo Love - Original.txt
│   │   ├── Eyedress - Jealous.txt
│   │   ├── Foster The People - Pumped Up Kicks.txt
│   │   ├── Ghostemane - Fed Up.txt
│   │   ├── Green Day - When I Come Around.txt
│   │   ├── JKRSECHO - Maneater - Sped Up.txt
│   │   ├── Just Lowkey - Call Out My Name Sped Up.txt
│   │   ├── Kali Uchis - Moonlight.txt
│   │   ├── Kill EvaENCASSATOR - Psycho Dreams.txt
│   │   ├── Kordhell - A MILLION WAYS TO MURDER.txt
│   │   ├── Lady Gaga - Bloody Mary.txt
│   │   ├── LUM!XGabry PonteRobin Schulz - Monster - Robin Schulz Remix.txt
│   │   ├── Mac DeMarco - My Kind of Woman.txt
│   │   ├── Martin Artetacreamy1111 Music Group - Past Lives.txt
│   │   ├── MC Kaique da VPDJ SKYPE - Taca a Xereca pra Mim.txt
│   │   ├── MC MazzieDJ NpcSizeDJ Wizard - Saka Saka Saka.txt
│   │   ├── MGMT - Kids.txt
│   │   ├── MGMT - Time to Pretend.txt
│   │   ├── Miki Matsubara - Mayonaka no Door  Stay With Me.txt
│   │   ├── MoonDeity - WAKE UP!.txt
│   │   ├── Mr.Kitty - Neglect.txt
│   │   ├── Murat Nasyrov - Мальчик хочет в Тамбов.txt
│   │   ├── NBSPLV - The Lost Soul Down - Slowed & Reverb.txt
│   │   ├── NXCREThe Villains - Usurper.txt
│   │   ├── ONIMXRUSTRAWANGLE - PSYCHO CRUISE.txt
│   │   ├── ooes - ночь.txt
│   │   ├── Pretty Girl - Higher.txt
│   │   ├── Putin's Bird - Lay All Your Love on Me (Slowed and Reverb).txt
│   │   ├── Rosa WaltonHallie Coggins - I Really Want to Stay at Your House.txt
│   │   ├── System Of A Down - Toxicity.txt
│   │   ├── Teya Dora - Džanum.txt
│   │   ├── The Drums - Money.txt
│   │   ├── Thug Life - All Eyez on Me Remix.txt
│   │   ├── Travis ScottPlayboi Carti - FE!N (feat. Playboi Carti).txt
│   │   ├── Vierre Cloud - moment.txt
│   │   ├── WallowsClairo - Are You Bored Yet (feat. Clairo).txt
│   │   ├── will.i.amBritney Spears - Scream & Shout.txt
│   │   └── Wrld2Luis - Pure Imagination (Slowed & Reverb).txt
│   ├── scripts/
│   │   ├── album-art
│   │   ├── music.png
│   │   └── ncmpcpp-art
│   ├── catalog.conf
│   ├── config
│   ├── config-art
│   ├── cover.sh
│   ├── cover_obs.sh
│   ├── default_cover.png
│   ├── error.log
│   ├── README.md
│   ├── tsession
│   └── visualizer.conf
├── nvim/
│   ├── .git/
│   │   ├── hooks/
│   │   │   ├── applypatch-msg.sample
│   │   │   ├── commit-msg.sample
│   │   │   ├── fsmonitor-watchman.sample
│   │   │   ├── post-update.sample
│   │   │   ├── pre-applypatch.sample
│   │   │   ├── pre-commit.sample
│   │   │   ├── pre-merge-commit.sample
│   │   │   ├── pre-push.sample
│   │   │   ├── pre-rebase.sample
│   │   │   ├── pre-receive.sample
│   │   │   ├── prepare-commit-msg.sample
│   │   │   ├── push-to-checkout.sample
│   │   │   ├── sendemail-validate.sample
│   │   │   └── update.sample
│   │   ├── info/
│   │   │   └── exclude
│   │   ├── logs/
│   │   │   ├── refs/
│   │   │   │   ├── heads/
│   │   │   │   │   └── main
│   │   │   │   └── remotes/
│   │   │   │       └── origin/
│   │   │   │           ├── HEAD
│   │   │   │           └── main
│   │   │   └── HEAD
│   │   ├── objects/
│   │   │   ├── 05/
│   │   │   │   ├── 1ba2e0f35d4f03c226b2002b4ce5f1b20b2102
│   │   │   │   └── d0d1ae511e05df069edb1490a45d8de42c0a05
│   │   │   ├── 09/
│   │   │   │   └── 87adf17274da71215d9acf27043e0a558175c9
│   │   │   ├── 0c/
│   │   │   │   └── 7d9cefa99b01a6dadff495fd91ae52a15e756a
│   │   │   ├── 0e/
│   │   │   │   └── b7d42b3014c31a6739ba7fb649b8f4b4086c96
│   │   │   ├── 0f/
│   │   │   │   └── da20c13fe433b71d584bfb98e3cafc02cfc203
│   │   │   ├── 15/
│   │   │   │   └── ff558ff4b682f3572214f388d5b0b3efee5408
│   │   │   ├── 29/
│   │   │   │   └── 813957a3e7eea08b5b523313d4a4ac60370a6f
│   │   │   ├── 35/
│   │   │   │   └── ba6cf7b027a5cd1a26048baf6af8877b4fd434
│   │   │   ├── 36/
│   │   │   │   └── b143653a3a41cf848de797e16dc55fed6eb0b7
│   │   │   ├── 3a/
│   │   │   │   └── 19ad4004d308e5e69deee2caacc1e988c0622d
│   │   │   ├── 3e/
│   │   │   │   └── 1667ef3c5c5f74ba0783eb50984f5e2700948c
│   │   │   ├── 42/
│   │   │   │   └── 6b6747be3f3011413df644e54e1b7f0c81c485
│   │   │   ├── 44/
│   │   │   │   └── 764e4ddb9ffab32d2dd523498a332c74e50613
│   │   │   ├── 47/
│   │   │   │   └── 8df019f5d56a565b396fc96ee6a0ca499f8905
│   │   │   ├── 59/
│   │   │   │   └── f23d053a047a0c6c555fea2fc4b7b26201e64f
│   │   │   ├── 64/
│   │   │   │   └── 74776f36ae062e7fd0e63bbfa3326214bed157
│   │   │   ├── 6d/
│   │   │   │   ├── 602e908d69a8935cf87cc7769f75e56e59046b
│   │   │   │   └── b16815ac09ba95a2e9bf83d482ca07d45f9802
│   │   │   ├── 76/
│   │   │   │   └── da790a27dbe470a9cb8d7e6e7c874fc0656cc7
│   │   │   ├── 7b/
│   │   │   │   └── 013c037487b454c9f08ce22ee023f7170f601a
│   │   │   ├── 7c/
│   │   │   │   └── 721f79770050e6425fe84948e98d4cb01edda5
│   │   │   ├── 8f/
│   │   │   │   └── 4b09ef0365cbba82889e88f83b5642572bd881
│   │   │   ├── 93/
│   │   │   │   ├── 5311d8a4f07ea2912f0e8ad7cc0bcadd212185
│   │   │   │   └── 5ea570afe449fc86d9c88dd47eacb5c345a68e
│   │   │   ├── 94/
│   │   │   │   ├── 00ef8fbd901e8e2e086a21fafa4e6b118c8919
│   │   │   │   └── 0ba67ab60bcc0bd730b6108c6cf78048926f7a
│   │   │   ├── 96/
│   │   │   │   └── 68de5d2f6bfec1778f02596f73f35ec3fc9c10
│   │   │   ├── 9b/
│   │   │   │   └── dfbf34efb98516ae5a221dc08975afe6417e2b
│   │   │   ├── a4/
│   │   │   │   └── c2bbf43c5e2b77c2e19038d7ec6eb842a9c971
│   │   │   ├── a9/
│   │   │   │   └── 6b347161101786edab7bbb00c7d8c8f94fab95
│   │   │   ├── b3/
│   │   │   │   └── 2a024a122a1b311e7a9b12f9a41565d67212d6
│   │   │   ├── c4/
│   │   │   │   └── a05091b6627ec1ad963c345507df0f7fd4b422
│   │   │   ├── c8/
│   │   │   │   ├── 2dca1ffa350b6534930d3e9b74eb3dab67ef61
│   │   │   │   └── 85d131100c6a21ac730e3c4bc5570f1f12c9d8
│   │   │   ├── cb/
│   │   │   │   └── 603524662eb6a64176c4130a2494fa96247d61
│   │   │   ├── d0/
│   │   │   │   ├── 0ba53da47e782fbd41d43267f2f57df0f508b8
│   │   │   │   └── c602f5f155d4d1261609219e9b8a61e936d681
│   │   │   ├── da/
│   │   │   │   └── 4779c383eeeb9436a3562fade9cb55dbfaa641
│   │   │   ├── dc/
│   │   │   │   └── 0deaa438283de4d0a3ae7ed3add31e4fa501bd
│   │   │   ├── e6/
│   │   │   │   └── 811a167b85bfde7a965f5fd3d12baf1e1b816d
│   │   │   ├── f5/
│   │   │   │   └── 816bc7ea35c1951406020835f1e5628ae3cb52
│   │   │   ├── f8/
│   │   │   │   └── 025f63dec8099b1244957523ab9a47c52690e1
│   │   │   ├── fd/
│   │   │   │   └── cd9dcd2182e57d0787c1df0ded4a91a5766cfa
│   │   │   ├── fe/
│   │   │   │   └── 0b30d1f839ff414b4a94cbb03d32d32f254a85
│   │   │   └── pack/
│   │   │       ├── pack-440dac131253bb09909622c8997bd0ac56165be2.idx
│   │   │       ├── pack-440dac131253bb09909622c8997bd0ac56165be2.pack
│   │   │       └── pack-440dac131253bb09909622c8997bd0ac56165be2.rev
│   │   ├── refs/
│   │   │   ├── heads/
│   │   │   │   └── main
│   │   │   └── remotes/
│   │   │       └── origin/
│   │   │           ├── HEAD
│   │   │           └── main
│   │   ├── config
│   │   ├── description
│   │   ├── HEAD
│   │   ├── index
│   │   └── packed-refs
│   ├── colors/
│   │   └── material-you.lua
│   ├── lua/
│   │   ├── plugins/
│   │   │   ├── astrocore.lua
│   │   │   ├── astrolsp.lua
│   │   │   ├── astroui.lua
│   │   │   ├── mason.lua
│   │   │   ├── none-ls.lua
│   │   │   ├── treesitter.lua
│   │   │   └── user.lua
│   │   ├── community.lua
│   │   ├── lazy_setup.lua
│   │   └── polish.lua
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
│   │   ├── battery.py
│   │   ├── battery_watch.py
│   │   ├── record.sh
│   │   └── toggle-floating.sh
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
│       ├── inhibit-lid.service
│       └── phylax.service
├── Thunar/
│   └── uca.xml
├── waybar/
│   ├── scripts/
│   │   ├── battery-charge-behaviour.py
│   │   ├── brightness.sh
│   │   ├── clock.py
│   │   ├── launch-memento.py
│   │   ├── launch-memento.sh
│   │   ├── lifespan.py
│   │   ├── power-profile.py
│   │   ├── power.py
│   │   └── powerbank.py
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
