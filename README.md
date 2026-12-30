# Arch Linux TVBox (Samsung R530)

Лёгкая автономная ТВ-приставка на базе **Arch Linux (x86-64)**, **Openbox**, **Chromium**, **mpv** и **yt-dlp** с веб-пультом со смартфона (через QR-код), управлением с Numpad, автопереключением HDMI и обходом DPI (`zapret`).

Сборка сделана и протестирована на ноутбуке **Samsung R530** (Intel Pentium Dual-Core T4300, 3 ГБ ОЗУ, Intel GMA 4500M). Для запуска на другом железе проверьте имена ваших интерфейсов (`xrandr`, `ip a`, `pactl list cards short`) и подберите свою стратегию `zapret` через `blockcheck.sh`.

## Необходимые пакеты
```bash
sudo pacman -S --needed xorg-server xorg-xinit xorg-xrandr xf86-video-intel mesa libva-intel-driver openbox chromium mpv yt-dlp pipewire pipewire-alsa pipewire-pulse wireplumber pavucontrol dunst libnotify xdotool xclip qrencode jq zram-generator
