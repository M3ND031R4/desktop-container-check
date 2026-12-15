#!/usr/bin/env bash
set -euo pipefail
cd "$HOME"
test "$(id -un)" = panelcheck
test -r /dev/kvm && test -w /dev/kvm || { echo 'KVM not accessible'; exit 4; }
test -S "$XDG_RUNTIME_DIR/bus"
export XDG_CURRENT_DESKTOP=MATE XDG_SESSION_TYPE=x11 DESKTOP_SESSION=mate
export GTK_MODULES=gail:atk-bridge
export QT_ACCESSIBILITY=1
export OMP_THREAD_LIMIT=1
export LIBGL_ALWAYS_SOFTWARE=1
systemctl --user import-environment DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE DESKTOP_SESSION GTK_MODULES LIBGL_ALWAYS_SOFTWARE
dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE
gsettings set org.gnome.desktop.interface toolkit-accessibility true
mate-session >mate.log 2>&1 &
sleep 5
if ! pgrep -x marco >/dev/null; then marco >marco.log 2>&1 & fi
gui='/opt/docker-desktop/Docker Desktop'
test -x "$gui" || gui='/opt/docker-desktop/bin/docker-desktop'
test -x "$gui"
echo "Starting Desktop on the private X display."
"$gui" --force-renderer-accessibility >desktop.log 2>&1 &
/usr/bin/python3 -u check.py
