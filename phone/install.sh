#!/bin/bash
# Sets up the phone line on a fresh Ubuntu 24.04 machine. Safe to run again after an update.
#   sudo bash phone/install.sh
# Add --with-model to try a language model too (see README).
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

echo "== Bertha's ears and voice (about 600 MB the first time)"
as() { sudo -u dialadead env HOME="$DATA" "$@"; }
[ -x "$DATA/py/bin/python" ] || as python3 -m venv "$DATA/py"
as "$DATA/py/bin/pip" install -q --upgrade internetarchive soundfile numpy onnxruntime vosk==0.3.45 kokoro-onnx faster-whisper
install -d -o dialadead -g dialadead "$DATA/models"
get() { # file, address, checksum
  [ -f "$DATA/models/$1" ] && return; as curl -fL --retry 3 -# -o "$DATA/models/$1.part" "$2"
  echo "$3  $DATA/models/$1.part" | sha256sum -c --quiet; mv "$DATA/models/$1.part" "$DATA/models/$1"; }
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get kokoro-v1.0.onnx $K/kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
get voices-v1.0.bin $K/voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
get vosk.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip 30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498
[ -d "$DATA/models/vosk-model-small-en-us-0.15" ] || as python3 -m zipfile -e "$DATA/models/vosk.zip" "$DATA/models"
as "$DATA/py/bin/python" -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8', download_root='$DATA/models/whisper')"

if [ "${1:-}" = --with-model ]; then
echo "== A language model for open conversation (about 1 GB). Off unless asked for: a small one guesses at facts"
if ! command -v ollama >/dev/null; then curl -fsSL https://ollama.com/install.sh | sh || echo "   Skipped. Run this script again later to retry."; fi
if command -v ollama >/dev/null; then
  install -d /etc/systemd/system/ollama.service.d
  printf '[Service]\nEnvironment=OLLAMA_KEEP_ALIVE=-1\nEnvironment=OLLAMA_NUM_PARALLEL=2\nEnvironment=OLLAMA_HOST=127.0.0.1:11434\n' > /etc/systemd/system/ollama.service.d/dialadead.conf
  systemctl daemon-reload; systemctl restart ollama; sleep 3
  ollama pull qwen2.5:1.5b && { grep -q '^DAD_LLM_URL=' "$ENV" || echo 'DAD_LLM_URL=http://127.0.0.1:11434' >> "$ENV"; } || echo "   Skipped."
fi
fi

echo "== Phone server"
# The sample settings that come with Asterisk open far more than we use. Keep them aside once, then use only ours.
[ -d /etc/asterisk.original ] || cp -a /etc/asterisk /etc/asterisk.original
find /etc/asterisk -mindepth 1 -maxdepth 1 -name '*.conf' -delete
bash "$PHONE/asterisk/render.sh" /etc/asterisk
chown -R root:asterisk /etc/asterisk; chmod 750 /etc/asterisk; chmod 640 /etc/asterisk/*.conf

echo "== Start everything, now and after every restart"
for s in service voice player; do sed "s#@PHONE@#$PHONE#;s#@NODE@#$(readlink -f "$(command -v node)")#" "$PHONE/systemd/dialadead-$s.service" > /etc/systemd/system/dialadead-$s.service; done
systemctl daemon-reload
systemctl enable -q asterisk dialadead-service dialadead-voice dialadead-player
systemctl restart asterisk dialadead-service dialadead-voice; sleep 20; systemctl restart dialadead-player; sleep 3
# A phone server must never sleep, lid open or shut.
systemctl mask -q sleep.target suspend.target hibernate.target hybrid-sleep.target
install -d /etc/systemd/logind.conf.d; printf '[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\nHandleLidSwitchDocked=ignore\n' > /etc/systemd/logind.conf.d/dialadead.conf

echo; echo "== Check"; curl -s http://127.0.0.1:8090/health || true; echo
# Every night and every song in Bertha's voice, made quietly in the background (a few hours). Until then she says them live.
if ! systemctl is-active -q dialadead-record; then
  as python3 -c "import json;open('$DATA/songs.txt','w').write('\n'.join(json.load(open('$PHONE/../songs.json'))['s']))"
  V="$DATA/py/bin/python $PHONE/voice/make_voices.py --model $DATA/models/kokoro-v1.0.onnx --voices $DATA/models/voices-v1.0.bin --out $DATA/voice"
  systemd-run -q --collect --unit=dialadead-record --uid=dialadead --nice=19 -p CPUWeight=10 bash -c "$V --shows $PHONE/../shows.json && $V --songs $DATA/songs.txt"
fi
echo; echo "Softphone app settings:"
echo "  Server:   $(hostname -I | awk '{print $1}')"; echo "  Username: softphone"; echo "  Password: $SOFTPHONE_PASS"; echo "  Then call any number, such as 1977."
