#!/usr/bin/env bash
set -euo pipefail
cd "$HOME"
test "$(id -un)" = panelcheck
test -r /dev/kvm && test -w /dev/kvm || { echo 'KVM not accessible'; exit 4; }
test -S "$XDG_RUNTIME_DIR/bus"
export XDG_CURRENT_DESKTOP=MATE XDG_SESSION_TYPE=x11 DESKTOP_SESSION=mate
export OMP_THREAD_LIMIT=1 LIBGL_ALWAYS_SOFTWARE=1
systemctl --user start dbus.service
busctl --user --no-pager status org.freedesktop.systemd1 > /dev/null
echo 'User bus and systemd manager confirmed'
systemctl --user import-environment DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_CURRENT_DESKTOP XDG_SESSION_TYPE DESKTOP_SESSION LIBGL_ALWAYS_SOFTWARE
dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE
mate-session >mate.log 2>&1 &
sleep 5
if ! pgrep -x marco >/dev/null; then marco >marco.log 2>&1 & fi
grep -E '^(Exec|TryExec)=' /usr/share/applications/docker-desktop.desktop
ldd '/opt/docker-desktop/Docker Desktop' | awk '/not found/{print "MISSING", $1}'
echo "Launching the installed Docker Desktop entry on the private display."
/opt/docker-desktop/bin/docker-desktop >desktop.log 2>&1 &
/usr/bin/python3 -u check.py
