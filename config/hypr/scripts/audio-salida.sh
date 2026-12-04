#!/bin/bash
# Alterna la salida de audio: Bocinas ⇄ TV (HDMI de la NVIDIA). Mueve también lo que ya está sonando.
tv=$(pactl list short sinks | awk '/hdmi/ && !/pci-0000_00_1f/ {print $2; exit}')
lap=$(pactl list short sinks | awk '/Speaker|analog|skl_hda.*HiFi.*Speaker/ {print $2; exit}')
[ -z "$lap" ] && lap=$(pactl list short sinks | awk '/pci-0000_00_1f/ && !/hdmi|HDMI/ {print $2; exit}')
actual=$(pactl get-default-sink)
case "$1" in tv) dest=$tv ;; lap) dest=$lap ;; *) [ "$actual" = "$tv" ] && dest=$lap || dest=$tv ;; esac
if [ -z "$dest" ]; then
    notify-send -a osd "Audio (・_・;)" "No encuentro la salida de la TV. ¿Está conectada por HDMI?"; exit 1
fi
pactl set-default-sink "$dest"
for i in $(pactl list short sink-inputs | cut -f1); do pactl move-sink-input "$i" "$dest" 2>/dev/null; done
[ "$dest" = "$tv" ] && n="TV ♡" || n="Bocinas de la laptop ♡"
notify-send -a osd "Audio (≧◡≦)" "Ahora suena en: $n"
