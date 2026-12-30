#!/bin/bash
export DISPLAY=:0
CARD="alsa_card.pci-0000_00_1b.0"
LAST_STATE=""

while true; do
    if xrandr | grep -q "HDMI1 connected"; then
        STATE="connected"
    else
        STATE="disconnected"
    fi

    if [ "$STATE" != "$LAST_STATE" ]; then
        if [ "$STATE" = "connected" ]; then
            xrandr --output HDMI1 --mode 1280x720 --rate 60 --primary --output LVDS1 --off
            pactl set-card-profile "$CARD" output:hdmi-stereo 2>/dev/null
        else
            xrandr --output LVDS1 --auto --primary --output HDMI1 --off
            pactl set-card-profile "$CARD" output:analog-stereo 2>/dev/null
        fi
        LAST_STATE="$STATE"
    fi
    sleep 1.5
done
