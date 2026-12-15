#!/usr/bin/env bash
set -euo pipefail
cd "$HOME"
test "$(id -un)" = panelcheck
test -r /dev/kvm && test -w /dev/kvm || { echo 'KVM not accessible'; exit 4; }
test -S "$XDG_RUNTIME_DIR/bus"
export XDG_CURRENT_DESKTOP=MATE XDG_SESSION_TYPE=x11 DESKTOP_SESSION=mate
export OMP_THREAD_LIMIT=1 LIBGL_ALWAYS_SOFTWARE=1
export XDG_CONFIG_HOME="$HOME/.config" XDG_STATE_HOME="$HOME/.local/state"
export XDG_DATA_HOME="$HOME/.local/share" XDG_CACHE_HOME="$HOME/.cache"
export DOCKER_CONFIG="$HOME/.docker"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_STATE_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$DOCKER_CONFIG"
for dir in "$XDG_CONFIG_HOME" "$XDG_STATE_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$DOCKER_CONFIG" "$XDG_RUNTIME_DIR"; do
  test -O "$dir" && test -w "$dir" || { echo "Profile is not private and writable"; exit 6; }
done
/usr/bin/python3 -I -B - <<'PY'
import os,fcntl
with open("/dev/kvm","r+b",buffering=0) as kvm:
    if fcntl.ioctl(kvm,0xae00,0)!=12:
        raise RuntimeError("unsupported KVM API")
    print("KVM API 12 available to desktop user")
PY
systemctl --user start dbus.service
busctl --user --no-pager status org.freedesktop.systemd1 > /dev/null
echo 'User bus and systemd manager confirmed'
systemctl --user import-environment XDG_CONFIG_HOME XDG_STATE_HOME XDG_DATA_HOME XDG_CACHE_HOME DOCKER_CONFIG DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_CURRENT_DESKTOP XDG_SESSION_TYPE DESKTOP_SESSION LIBGL_ALWAYS_SOFTWARE
dbus-update-activation-environment --systemd XDG_CONFIG_HOME XDG_STATE_HOME XDG_DATA_HOME XDG_CACHE_HOME DOCKER_CONFIG DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE
mate-session >mate.log 2>&1 &
sleep 8
if ! pgrep -x marco >/dev/null; then marco >marco.log 2>&1 & fi
grep -E '^(Exec|TryExec)=' /usr/share/applications/docker-desktop.desktop
ldd '/opt/docker-desktop/Docker Desktop' | awk '/not found/{print "MISSING", $1}'
test -n "$(xdotool getdisplaygeometry)"
xdotool mousemove 4 4
echo "Launching the installed Docker Desktop entry on the private display."
/opt/docker-desktop/bin/docker-desktop >desktop.log 2>&1 &
/usr/bin/python3 -u check.py
