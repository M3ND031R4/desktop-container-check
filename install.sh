#!/usr/bin/env bash
# One disposable Ubuntu 24.04 hosted machine only.
set -euo pipefail
test "$GITHUB_REPOSITORY" = M3ND031R4/desktop-container-check
test "$TEST_ENVIRONMENT" = github-hosted
test "$MANUAL_TERMS" = accepted
test "$RUNNER_OS" = Linux
test "$(uname -m)" = x86_64
test "$(ps -p 1 -o comm=)" = systemd
test -c /dev/kvm || { echo "KVM device unavailable"; exit 2; }
test "$(df --output=avail -B1 . | tail -1)" -gt 7516192768
test "$(awk '/MemTotal/ {print $2}' /proc/meminfo)" -ge 4000000
echo "Host has systemd, KVM device, memory and storage."
gcc -static -Os -Wall -Wextra -Werror -o probe probe.c
test "$(./probe check)" = sum=8
tar --owner=0 --group=0 --numeric-owner --mtime=@0 -cf local.tar probe
sha256sum local.tar probe
pkg=/var/tmp/docker-desktop-amd64.deb
test ! -e "$pkg"
curl --proto '=https' --proto-redir '=https' -fsSL --max-time 160 \
  https://desktop.docker.com/linux/main/amd64/247973/docker-desktop-amd64.deb -o "$pkg"
echo "adefd45681a224a57734e818476b9b2e45a4c00ad74afbe232831e3acdab46af  $pkg" | sha256sum -c -
test "$(dpkg-deb -f "$pkg" Package)" = docker-desktop
dpkg-deb -f "$pkg" Version | grep '^4\.102\.0'
sudo apt-get -qq update
sudo env DEBIAN_FRONTEND=noninteractive apt-get -q -y --no-install-recommends --no-remove install \
  "$pkg" xvfb xauth xdotool x11-utils gnome-terminal at-spi2-core python3-pyatspi python3-pil \
  python3-gi tesseract-ocr tesseract-ocr-eng dbus-x11 mate-session-manager mate-settings-daemon \
  mate-panel marco mate-desktop-common mate-themes qemu-system-x86 fonts-dejavu-core >"$RUNNER_TEMP/packages.log"
dpkg -L docker-desktop | grep -E '/(Docker Desktop|docker-desktop|docker-desktop.desktop) qemu-system-x86 mate-session-manager python3-pil tesseract-ocr
getent group kvm >/dev/null
test "$(stat -c %G /dev/kvm)" = kvm || { echo 'KVM has no standard group'; exit 3; }
# No administrator rights, Docker Engine group, password or persistent login.
sudo useradd --create-home --groups kvm --shell /bin/bash panelcheck
u=$(id -u panelcheck)
sudo systemctl start "user@$u.service"
sudo install -o panelcheck -g panelcheck -m 0600 local.tar check.py session.sh /home/panelcheck/
cd /var/tmp
sudo --user panelcheck --set-home env -i HOME=/home/panelcheck USER=panelcheck LOGNAME=panelcheck TEST_AGREEMENT="$MANUAL_TERMS" \
  LANG=C.UTF-8 LANGUAGE=en PATH=/usr/local/bin:/usr/bin:/bin XDG_RUNTIME_DIR="/run/user/$u" \
  DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$u/bus" \
  xvfb-run --auto-servernum -s '-screen 0 1440x940x24 -nolisten tcp' bash /home/panelcheck/session.sh
 | head -15
dpkg-query -W docker-desktop qemu-system-x86 mate-session-manager python3-pil tesseract-ocr
getent group kvm >/dev/null
test "$(stat -c %G /dev/kvm)" = kvm || { echo 'KVM has no standard group'; exit 3; }
# No administrator rights, Docker Engine group, password or persistent login.
sudo useradd --create-home --groups kvm --shell /bin/bash panelcheck
u=$(id -u panelcheck)
sudo systemctl start "user@$u.service"
sudo install -o panelcheck -g panelcheck -m 0600 local.tar check.py session.sh /home/panelcheck/
cd /var/tmp
sudo --user panelcheck --set-home env -i HOME=/home/panelcheck USER=panelcheck LOGNAME=panelcheck \
  LANG=C.UTF-8 LANGUAGE=en PATH=/usr/local/bin:/usr/bin:/bin XDG_RUNTIME_DIR="/run/user/$u" \
  DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$u/bus" \
  xvfb-run --auto-servernum -s '-screen 0 1440x940x24 -nolisten tcp' bash /home/panelcheck/session.sh
