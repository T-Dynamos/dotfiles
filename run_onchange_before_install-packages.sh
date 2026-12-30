#!/usr/bin/env bash
set -euo pipefail

# Install missing Arch packages, Python dependencies, and Charmbracelet Crush
# before chezmoi applies dotfiles.

ARCH_PACKAGES=(
  # Window manager & Wayland core
  sway
  swaybg
  swayidle
  swaylock
  swaync
  fprintd
  lightdm
  lightdm-slick-greeter
  waybar
  wofi
  xorg-xwayland
  xorg-xrdb
  xdg-desktop-portal
  xdg-desktop-portal-wlr
  lxqt-policykit

  # Terminal, editor, browser & file manager
  kitty
  fish
  neovim
  firefox
  thunar
  btop

  # Screenshots, clipboard, audio, power & networking
  grim
  slurp
  jq
  wl-clipboard
  wf-recorder
  hyprpicker
  brightnessctl
  pamixer
  playerctl
  libpulse
  networkmanager
  networkmanager-dmenu
  bluez
  bluez-utils

  # Media, fonts & toolchains
  mpd
  ncmpcpp
  ttf-jetbrains-mono-nerd
  python
  python-pip
  python-pillow
  go

  # Bar shader build & Wayland/GL/PipeWire runtime
  gcc
  cmake
  pkgconf
  pciutils
  dkms
  linux-headers
  wayland
  wayland-protocols
  wlr-protocols
  libglvnd
  mesa
  pipewire

  # Local AI stack
  llama-cpp
  ggml-vulkan
)

AUR_PACKAGES=(
  woomer-sway
  ryzen_smu-dkms-git
)

if command -v pacman >/dev/null 2>&1; then
  missing_arch=()
  for pkg in "${ARCH_PACKAGES[@]}"; do
    if ! pacman -Qq "$pkg" >/dev/null 2>&1; then
      missing_arch+=("$pkg")
    fi
  done

  if [ "${#missing_arch[@]}" -gt 0 ]; then
    echo "Installing missing Arch packages: ${missing_arch[*]}"
    sudo pacman -S --needed --noconfirm "${missing_arch[@]}"
  fi

  aur_helper=""
  if command -v yay >/dev/null 2>&1; then
    aur_helper="yay"
  elif command -v paru >/dev/null 2>&1; then
    aur_helper="paru"
  fi

  if [ -n "$aur_helper" ]; then
    missing_aur=()
    for pkg in "${AUR_PACKAGES[@]}"; do
      if ! pacman -Qq "$pkg" >/dev/null 2>&1; then
        missing_aur+=("$pkg")
      fi
    done
    if [ "${#missing_aur[@]}" -gt 0 ]; then
      echo "Installing missing AUR packages via $aur_helper: ${missing_aur[*]}"
      "$aur_helper" -S --needed --noconfirm "${missing_aur[@]}"
    fi
  fi
fi

# Ensure Material You Python dependency is installed
if command -v python3 >/dev/null 2>&1 && ! python3 -c "import materialyoucolor" >/dev/null 2>&1; then
  echo "Installing materialyoucolor Python package..."
  pip install --user --break-system-packages materialyoucolor
fi

# Install Charmbracelet Crush if missing
if ! command -v crush >/dev/null 2>&1; then
  if command -v go >/dev/null 2>&1; then
    echo "Installing charmbracelet/crush via go install..."
    go install github.com/charmbracelet/crush@latest
    mkdir -p "$HOME/.local/bin"
    ln -sf "$(go env GOPATH)/bin/crush" "$HOME/.local/bin/crush"
  else
    echo "Warning: 'go' is not installed; skipping charmbracelet/crush installation." >&2
  fi
fi

# Auto-configure LightDM (slick-greeter + Material style + fingerprint) and swaylock PAM
if command -v lightdm >/dev/null 2>&1; then
  if [ -f /etc/lightdm/lightdm.conf ] && ! grep -q '^greeter-session=lightdm-slick-greeter' /etc/lightdm/lightdm.conf; then
    sudo sed -i 's|^#*greeter-session=.*|greeter-session=lightdm-slick-greeter|' /etc/lightdm/lightdm.conf
  fi

  if [ -f "$HOME/.config/wallpaper" ] && [ ! -f /usr/share/pixmaps/lightdm-wallpaper.png ]; then
    sudo install -Dm644 "$HOME/.config/wallpaper" /usr/share/pixmaps/lightdm-wallpaper.png
  fi

  if [ ! -f /etc/lightdm/slick-greeter.conf ]; then
    sudo tee /etc/lightdm/slick-greeter.conf >/dev/null <<'EOF'
[Greeter]
background=/usr/share/pixmaps/lightdm-wallpaper.png
background-color=#0A0D1B
draw-user-backgrounds=false
draw-grid=false
show-hostname=false
show-a11y=false
theme-name=Breeze-Dark
icon-theme-name=Qogir-Dark
font-name=JetBrainsMono Nerd Font 11
EOF
  fi

  if [ -f /etc/pam.d/lightdm ] && ! grep -q 'pam_fprintd.so' /etc/pam.d/lightdm; then
    sudo sed -i '0,/^auth/{s|^auth|auth        sufficient  pam_fprintd.so\nauth|}' /etc/pam.d/lightdm
  fi

  if ! systemctl is-enabled --quiet lightdm.service 2>/dev/null; then
    sudo systemctl enable lightdm.service
  fi
fi

if [ -f /etc/pam.d/swaylock ] && ! grep -q 'pam_fprintd.so' /etc/pam.d/swaylock; then
  sudo tee /etc/pam.d/swaylock >/dev/null <<'EOF'
#%PAM-1.0
auth sufficient pam_unix.so try_first_pass likeauth nullok nodelay
auth sufficient pam_fprintd.so max-tries=1 timeout=5
auth include login
EOF
fi

# Allow wheel group to toggle CPU boost for Waybar's ultra-saver power profile
if [ ! -f /etc/tmpfiles.d/cpu-boost.conf ]; then
  echo 'z /sys/devices/system/cpu/cpufreq/boost 0664 root wheel -' | sudo tee /etc/tmpfiles.d/cpu-boost.conf >/dev/null
  sudo systemd-tmpfiles --create /etc/tmpfiles.d/cpu-boost.conf || true
fi

# Allow wheel group to cycle battery charge_behaviour without sudo
UDEV_BATTERY_RULE='/etc/udev/rules.d/99-battery-charge-behaviour.rules'
UDEV_BATTERY_CONTENT='SUBSYSTEM=="power_supply", KERNEL=="BAT0", ACTION=="add|change", RUN+="/usr/bin/chgrp wheel /sys/class/power_supply/BAT0/charge_behaviour", RUN+="/usr/bin/chmod 0664 /sys/class/power_supply/BAT0/charge_behaviour"'
if [ ! -f "$UDEV_BATTERY_RULE" ] || [ "$(cat "$UDEV_BATTERY_RULE")" != "$UDEV_BATTERY_CONTENT" ]; then
  echo "$UDEV_BATTERY_CONTENT" | sudo tee "$UDEV_BATTERY_RULE" >/dev/null
  sudo udevadm control --reload-rules
  sudo udevadm trigger --subsystem-match=power_supply
fi

# Configure ryzen_smu + RyzenAdj + passwordless sudo for Waybar ultra-saver / ultra-performance profiles (AMD only)
if grep -qi "authenticamd" /proc/cpuinfo 2>/dev/null; then
  RYZEN_MODULES_CONF="/etc/modules-load.d/ryzen_smu.conf"
  if [ ! -f "$RYZEN_MODULES_CONF" ] || ! grep -qx "ryzen_smu" "$RYZEN_MODULES_CONF"; then
    echo "ryzen_smu" | sudo tee "$RYZEN_MODULES_CONF" >/dev/null
  fi
  sudo modprobe ryzen_smu 2>/dev/null || echo "Warning: could not load ryzen_smu module (if Secure Boot is on, enroll the DKMS MOK key)." >&2

  if [ ! -x /usr/local/bin/ryzenadj ]; then
    echo "Building and installing RyzenAdj to /usr/local/bin/ryzenadj..."
    tmp_ryzen="$(mktemp -d)"
    if git clone --depth 1 https://github.com/FlyGoat/RyzenAdj.git "$tmp_ryzen/RyzenAdj"; then
      cmake -S "$tmp_ryzen/RyzenAdj" -B "$tmp_ryzen/RyzenAdj/build" -DCMAKE_BUILD_TYPE=Release
      cmake --build "$tmp_ryzen/RyzenAdj/build" -j"$(nproc)"
      sudo install -o root -g root -m 0755 "$tmp_ryzen/RyzenAdj/build/ryzenadj" /usr/local/bin/ryzenadj
    fi
    rm -rf "$tmp_ryzen"
  fi

  RYZEN_SUDOERS="/etc/sudoers.d/ryzenadj"
  if [ -x /usr/local/bin/ryzenadj ] && [ ! -f "$RYZEN_SUDOERS" ]; then
    tmp_sudoers="$(mktemp)"
    printf "%s ALL=(root) NOPASSWD: /usr/local/bin/ryzenadj\n" "${USER}" > "$tmp_sudoers"
    if sudo visudo -cf "$tmp_sudoers"; then
      sudo install -o root -g root -m 0440 "$tmp_sudoers" "$RYZEN_SUDOERS"
    fi
    rm -f "$tmp_sudoers"
  fi
fi
