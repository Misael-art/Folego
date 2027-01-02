"""Reversible crash evidence: journal retention/sync and kernel diagnostics.

Requested on 26/11/2026 after abrupt cuts left no cause in the journal. The
BigLinux defaults keep 50 MB of journal (a few hours), sync ordinary messages
every 5 min and boot with ``nomce nowatchdog nosoftlockup tsc=nowatchdog``.

The option owns exactly two drop-ins and never edits ``/etc/default/grub`` or
``journald.conf``. Enabling writes them and regenerates GRUB; disabling removes
them and regenerates GRUB. Any other content at those paths is foreign and
blocks both directions. Kernel flags change only on the next boot.
"""
from __future__ import annotations

import re
import uuid

JOURNALD_DIR = "/etc/systemd/journald.conf.d"
JOURNALD_DROPIN = f"{JOURNALD_DIR}/60-folego-crash-evidence.conf"
GRUB_DIR = "/etc/default/grub.d"
GRUB_DROPIN = f"{GRUB_DIR}/90-folego-crash-evidence.cfg"
GRUB_OUTPUT = "/boot/grub/grub.cfg"
FLAGS = ("nomce", "nowatchdog", "nosoftlockup", "tsc=nowatchdog")
ACTIONS = ("enable", "disable")

JOURNALD_TEXT = (
    "# Gerado pelo Fôlego (evidência de cortes). Desative a opção no Fôlego\n"
    "# ou remova este arquivo para voltar à configuração do sistema.\n"
    "[Journal]\n"
    "SystemMaxUse=500M\n"
    "SyncIntervalSec=15s\n")

GRUB_TEXT = (
    "# Gerado pelo Fôlego (evidência de cortes). Remove do boot as opções que\n"
    "# escondem erros de máquina e travamentos. Desative a opção no Fôlego ou\n"
    "# remova este arquivo e regenere o GRUB para voltar.\n"
    "_folego_out=\n"
    "case $- in *f*) _folego_glob= ;; *) _folego_glob=1; set -f ;; esac\n"
    "for _folego_word in $GRUB_CMDLINE_LINUX_DEFAULT; do\n"
    "  case \"$_folego_word\" in\n"
    "    " + "|".join(FLAGS) + ") ;;\n"
    "    *) _folego_out=\"${_folego_out:+$_folego_out }$_folego_word\" ;;\n"
    "  esac\n"
    "done\n"
    "if test -n \"$_folego_glob\"; then set +f; fi\n"
    "GRUB_CMDLINE_LINUX_DEFAULT=$_folego_out\n"
    "unset _folego_out _folego_word _folego_glob\n")


def cmdline_flags(cmdline: str) -> list[str]:
    words = cmdline.split()
    return [flag for flag in FLAGS if flag in words]


def file_state(text: str | None, expected: str) -> str:
    """``absent``, ``ours`` or ``foreign``; unreadable is handled by the caller."""
    if text is None:
        return "absent"
    return "ours" if text == expected else "foreign"


# One privileged shell, argv-only data, receipt written on every exit after the
# guards. The receipt names the stage reached so a failure is never read as
# "nothing happened": 1 files changed, 2 journald restarted, 3 GRUB regenerated.
_SCRIPT = r'''set -eu
umask 022
op="$1"; action="$2"; jdir="$3"; jfile="$4"; jtext="$5"; gdir="$6"; gfile="$7"; gtext="$8"; gout="$9"
receipt="$jfile.result-$op"
stage=0
test -d "$gdir" && test ! -L "$gdir" || exit 3
test ! -L "$jdir"
for path in "$jfile" "$gfile"; do
    test ! -L "$path"
done
if test -e "$jfile"; then printf %s "$jtext" | cmp -s - "$jfile" || exit 3; fi
if test -e "$gfile"; then printf %s "$gtext" | cmp -s - "$gfile" || exit 3; fi
mkdir -p "$jdir"
test ! -e "$receipt"
finish() {
    code=$?
    trap - EXIT
    printf '%s %s %s %s\n' "$op" "$action" "$code" "$stage" > "$receipt.tmp"
    chmod 0644 "$receipt.tmp"
    mv "$receipt.tmp" "$receipt"
    exit "$code"
}
trap finish EXIT
for old in "$jfile".result-*; do
    id=${old##*.result-}
    case "$id" in *[!a-f0-9]*) continue ;; esac
    if test "${#id}" = 32 && test ! -L "$old" && test -f "$old" && test "$old" != "$receipt"; then
        rm -f "$old"
    fi
done
stage=1
if test "$action" = enable; then
    printf %s "$jtext" > "$jfile.tmp-$op"; chmod 0644 "$jfile.tmp-$op"; mv "$jfile.tmp-$op" "$jfile"
    printf %s "$gtext" > "$gfile.tmp-$op"; chmod 0644 "$gfile.tmp-$op"; mv "$gfile.tmp-$op" "$gfile"
else
    rm -f "$jfile" "$gfile"
fi
printf 'files\n'
systemctl restart systemd-journald.service
stage=2
grub-mkconfig -o "$gout" >/dev/null
stage=3
'''


def command(action: str, operation_id: str | None = None) -> tuple[list[str], str]:
    if action not in ACTIONS:
        raise ValueError("Ação de evidência de cortes desconhecida")
    operation_id = operation_id or uuid.uuid4().hex
    if not re.fullmatch(r"[a-f0-9]{32}", operation_id):
        raise ValueError("ID de operação inválido")
    argv = ["pkexec", "/bin/sh", "-c", _SCRIPT, "folego-crash-evidence",
            operation_id, action, JOURNALD_DIR, JOURNALD_DROPIN, JOURNALD_TEXT,
            GRUB_DIR, GRUB_DROPIN, GRUB_TEXT, GRUB_OUTPUT]
    return argv, operation_id
