#!/bin/bash
# Sets up the phone line on a fresh Ubuntu 24.04 machine. Safe to run again after an update.
#   sudo bash phone/install.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Please run it with sudo: sudo bash phone/install.sh"; exit 1; }
PHONE=$(cd "$(dirname "$0")" && pwd); ENV=/etc/dialadead.env; DATA=/var/lib/dialadead
case "$PHONE" in /home/*) echo "Put the repo in /opt/dialadead first (see phone/README.md): the phone server can't read inside a home folder."; exit 1;; esac

echo "== Programs"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q asterisk asterisk-core-sounds-en ffmpeg python3-venv curl ca-certificates gnupg
node -e 'process.exit(+process.versions.node.split(".")[0]>=22?0:1)' 2>/dev/null || {
  curl -fsSL https://deb.nodesource.com/gpgkey/nodesource.gpg.key | gpg --dearmor --yes -o /usr/share/keyrings/nodesource.gpg
  echo "deb [signed-by=/usr/share/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list
  apt-get update -q; apt-get install -y -q nodejs; }

echo "== Folders and passwords"
id dialadead >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin dialadead
install -d -o dialadead -g dialadead -m 755 "$DATA" "$DATA"/{library,meta,stream,voice}
pass() { head -c 18 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 20; }
[ -f "$ENV" ] || ( umask 077; cat > "$ENV" <<EOF
DAD_DATA=$DATA
ARI_USER=player
ARI_PASS=$(pass)
SOFTPHONE_PASS=$(pass)
OLDPHONE_PASS=$(pass)
EOF
)
set -a; . "$ENV"; set +a

echo "== Python tools"
[ -x "$DATA/py/bin/python" ] || sudo -u dialadead python3 -m venv "$DATA/py"
sudo -u dialadead "$DATA/py/bin/pip" install -q internetarchive kokoro-onnx soundfile

echo "== Phone server"
# The sample settings that come with Asterisk open far more than we use. Keep them aside once, then use only ours.
[ -d /etc/asterisk.original ] || cp -a /etc/asterisk /etc/asterisk.original
find /etc/asterisk -mindepth 1 -maxdepth 1 -name '*.conf' -delete
bash "$PHONE/asterisk/render.sh" /etc/asterisk
chown -R root:asterisk /etc/asterisk; chmod 750 /etc/asterisk; chmod 640 /etc/asterisk/*.conf

echo "== Start everything, now and after every restart"
for s in service player; do sed "s#@PHONE@#$PHONE#" "$PHONE/systemd/dialadead-$s.service" > /etc/systemd/system/dialadead-$s.service; done
systemctl daemon-reload
systemctl enable -q asterisk dialadead-service dialadead-player
systemctl restart asterisk dialadead-service; sleep 3; systemctl restart dialadead-player; sleep 3
# A phone server must never sleep, lid open or shut.
systemctl mask -q sleep.target suspend.target hibernate.target hybrid-sleep.target
install -d /etc/systemd/logind.conf.d; printf '[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\nHandleLidSwitchDocked=ignore\n' > /etc/systemd/logind.conf.d/dialadead.conf

echo; echo "== Check"; curl -s http://127.0.0.1:8090/health || true; echo
echo; echo "Softphone app settings:"
echo "  Server:   $(hostname -I | awk '{print $1}')"; echo "  Username: softphone"; echo "  Password: $SOFTPHONE_PASS"; echo "  Then call any number, such as 1977."
