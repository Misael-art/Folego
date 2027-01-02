#!/usr/bin/env bash
# Run only from the user's graphical session after reviewing the offline build.
set -euo pipefail
umask 077
[[ $EUID -ne 0 && $# -eq 1 && $1 == /* ]]
cd "$1"
sha256sum --check --strict SHA256SUMS
name=folego-job-references
grep -Fxq "SocketUser=$EUID" "$name.socket"
# Pass reviewed digests, never source a user file in the privileged process.
digest=$(sha256sum SHA256SUMS | cut -d' ' -f1)
exec /usr/bin/pkexec /usr/bin/bash --noprofile --norc -c '
set -euo pipefail
export PATH=/usr/bin:/usr/sbin
umask 077
[[ $EUID == 0 && $1 == /* && $2 =~ ^[a-f0-9]{64}$ && $PKEXEC_UID == "$3" ]]
name=folego-job-references
bin=/usr/local/libexec/$name
unit=/etc/systemd/system/$name
for path in "$bin" "$unit.socket" "$unit@.service" "/run/$name.sock"; do
    [[ ! -e "$path" && ! -L "$path" ]] || { echo "Destino existente preservado: $path"; exit 1; }
done
for suffix in .socket @.service; do
    [[ -z $(systemctl show "$name$suffix" -p FragmentPath --value 2>/dev/null || :) ]]
done
stage=$(mktemp -d /var/tmp/folego-review.XXXXXXXX)
cd "$stage"
for item in "$name" "$name.socket" "$name@.service" SHA256SUMS; do
    [[ -f "$1/$item" && ! -L "$1/$item" ]]
    install -m600 -- "$1/$item" "$item"
done
echo "$2  SHA256SUMS" | sha256sum --check --strict
sha256sum "$name" "$name.socket" "$name@.service" | cmp - SHA256SUMS
grep -Fxq "SocketUser=$3" "$name.socket"
echo "Cópia para revisão: $stage"
install -D -m755 "$name" "$bin"
install -m644 "$name.socket" "$unit.socket"
install -m644 "$name@.service" "$unit@.service"
systemd-analyze verify "$unit.socket" "$unit@.service"
systemctl daemon-reload
systemctl enable --now "$name.socket"
systemctl is-active "$name.socket"
' folego-install "$PWD" "$digest" "$EUID"
