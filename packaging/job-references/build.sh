#!/usr/bin/env bash
# Offline, unprivileged build. Use a fresh private directory on persistent storage.
set -euo pipefail
umask 077
[[ $EUID -ne 0 && $# -eq 1 && $1 == /* ]]
src=$(cd "$(dirname "$0")" && pwd)
out=$1
mkdir -m700 "$out"
mkdir -m700 "$out"/{tmp,fixture,verify}
export TMPDIR="$out/tmp"
flags=(-std=c17 -O2 -Wall -Wextra -Werror -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fPIE -pie -Wl,-z,relro,-z,now)
cc "${flags[@]}" "$src/test.c" -o "$out/test"
(cd "$out/fixture" && "$out/test")
name=folego-job-references
cc "${flags[@]}" "$src/check.c" -o "$out/$name"
sed "s/@UID@/$EUID/g" "$src/$name.socket" > "$out/$name.socket"
cp "$src/$name@.service" "$out/"
sed "s|^ExecStart=.*|ExecStart=$out/$name|" "$out/$name@.service" > "$out/verify/$name@.service"
cp "$out/$name.socket" "$out/verify/"
systemd-analyze verify "$out/verify/$name.socket" "$out/verify/$name@.service"
(cd "$out" && sha256sum "$name" "$name.socket" "$name@.service" > SHA256SUMS)
