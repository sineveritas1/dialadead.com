#!/bin/bash
# Writes the Asterisk settings into a folder, with the passwords from the environment filled in.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); : "${ARI_USER:?}" "${ARI_PASS:?}" "${SOFTPHONE_PASS:?}" "${OLDPHONE_PASS:?}"
for f in "$here"/*.conf; do
  sed -e "s#@ARI_USER@#$ARI_USER#g;s#@ARI_PASS@#$ARI_PASS#g;s#@SOFTPHONE_PASS@#$SOFTPHONE_PASS#g;s#@OLDPHONE_PASS@#$OLDPHONE_PASS#g" \
      -e "s#@VOICE@#$(dirname "$here")/voice/recordings#g" "$f" > "$1/$(basename "$f")"
done
rm -f "$1/trunk.conf"
if [ -n "${VOIPMS_USER:-}" ]; then
  : "${VOIPMS_PASS:?}" "${VOIPMS_SERVER:?}"
  # The name goes in last: it is next to an @ in the address.
  sed -e "s#@VOIPMS_SERVER@#$VOIPMS_SERVER#g;s#@VOIPMS_PASS@#$VOIPMS_PASS#g;s#@VOIPMS_USER@#$VOIPMS_USER#g" "$here/trunk.conf.in" > "$1/trunk.conf"
fi
