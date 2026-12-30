"""Root side of the Deck kernel assistant. Fixed verbs over a private pipe.

The source of this file is handed to the distribution's Python by one pkexec
call, so a whole maintenance needs a single authentication. It imports only the
standard library, accepts no program, option, URL or destination from the
caller, and exits at end of input. Decisions and the ledger stay unprivileged.
"""
import hashlib
import json
import os
import re
import signal
import stat
import subprocess
import sys

PACKAGE, VERSION = "linux-big73", "7.3.11-10"
FILE = PACKAGE + "-" + VERSION + "-x86_64.pkg.tar.zst"
SHA256 = "c3abd9b12122ccfb2bc43316173e66cd4dd892d8497181a186e7b452978dc106"
SIZE = 157_577_123
SIGNATURE = (80, 16384)
CACHE = "/var/cache/pacman/pkg"
CFG = "/boot/grub/grub.cfg"
ENV = "/boot/grub/grubenv"
INITRD = r"initramfs-(?:\d+\.\d+-x86_64|linux-big73)\.img"
SELECTOR = r"gnulinux-advanced-[a-zA-Z0-9._+-]+>gnulinux-[a-zA-Z0-9._+ -]+"
# Never return the whole grub.cfg (credentials, other OSes, boot arguments).
MENU = (r"^(### (BEGIN|END) /etc/grub.d/10_linux ###|[[:blank:]]*(menuentry |submenu |"
        r"menuentry_id_option=|set default=|load_env|linux(efi)?[[:blank:]]|initrd(efi)?[[:blank:]]|[}]))")
OUTPUT = 4 * 1024**2
PATH = "/usr/bin"


def command(verb, arg=None):
    """The complete list of programs that can run as root."""
    if verb in ("environment", "check", "menu", "install"):
        if arg is not None:
            raise ValueError("argument")
        return {
            "environment": ["grub-editenv", ENV, "list"],
            "check": ["grub-script-check", CFG],
            "menu": ["grep", "-E", MENU, CFG],
            # Offline: the kernel, its hooks and pacman have nothing to fetch.
            "install": ["systemd-inhibit", "--what=shutdown:sleep:idle:handle-lid-switch", "--mode=block",
                        "--who=Folego", "--why=Kernel do Steam Deck", "unshare", "--net", "--",
                        "pacman", "-U", "--needed", "--noconfirm", CACHE + "/" + FILE],
        }[verb]
    if not isinstance(arg, str):
        raise ValueError("argument")
    if verb == "initrd" and re.fullmatch(INITRD, arg):
        return ["lsinitcpio", "--list", "/boot/" + arg]
    if verb == "select" and re.fullmatch(SELECTOR, arg):
        return ["grub-editenv", ENV, "set", "saved_entry=" + arg]
    raise ValueError("verb")


def copy(source, target, low, high, digest=None):
    """Hash the very bytes that are stored. The source belongs to the user."""
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with open(fd, "rb") as src:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not low <= info.st_size <= high:
            raise ValueError("source")
        part = target + ".folego"
        try:
            os.unlink(part)
        except FileNotFoundError:
            pass
        out = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
        try:
            with open(out, "wb") as dst:
                seen, left = hashlib.sha256(), info.st_size
                while left and (block := src.read(min(left, 1024**2))):
                    seen.update(block)
                    dst.write(block)
                    left -= len(block)
                if left or digest and seen.hexdigest() != digest:
                    raise ValueError("digest")
                dst.flush()
                os.fchmod(out, 0o644)
                os.fsync(out)
            os.replace(part, target)
        except BaseException:
            os.unlink(part)
            raise


def stage(source):
    """Only the pinned bytes ever reach the package cache."""
    if not isinstance(source, str) or not os.path.isabs(source) or os.path.basename(source) != FILE:
        raise ValueError("source")
    target = CACHE + "/" + FILE
    copy(source + ".sig", target + ".sig", *SIGNATURE)
    copy(source, target, SIZE, SIZE, SHA256)


def reset():
    for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(number, signal.SIG_DFL)


def run(argv, *, write):
    env = {"PATH": PATH, "HOME": "/root"}
    language = os.environ.get("LANG", "")
    if write and re.fullmatch(r"[a-zA-Z_]{1,12}(\.[a-zA-Z0-9-]{1,12})?", language):
        env["LANG"] = language  # update-grub writes the menu titles in this language.
    else:
        env["LC_ALL"] = "C"
    # A deadline may abandon a read, never ALPM, its hooks or GRUB.
    reply = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=env, cwd="/", start_new_session=True,
                           preexec_fn=reset, timeout=None if write else 60)
    if write:
        tail = (reply.stdout + b"\n" + reply.stderr)[-2000:].decode("utf-8", "replace")
        return {"code": reply.returncode, "out": "", "err": tail}
    if len(reply.stdout) > OUTPUT:
        raise ValueError("output")
    return {"code": reply.returncode, "out": reply.stdout.decode("utf-8", "replace"),
            "err": reply.stderr[-2000:].decode("utf-8", "replace")}


def answer(line):
    try:
        request = json.loads(line)
        verb, arg = request["verb"], request.get("arg")
        if verb == "stage":
            stage(arg)
            return {"code": 0, "out": "", "err": ""}
        return run(command(verb, arg), write=verb in ("install", "select"))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        return {"code": 255, "out": "", "err": type(exc).__name__ + " " + str(exc)[:200]}


def serve(source, sink):
    def send(reply):
        sink.write(json.dumps(reply).encode() + b"\n")
        sink.flush()

    send({"ready": True})
    while line := source.readline(8192):
        send(answer(line))


if __name__ == "__main__":
    # pkexec ties itself to the caller with SIGTERM. A lost GUI must not
    # interrupt a package transaction that is already running.
    for name in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(name, signal.SIG_IGN)
    os.umask(0o022)
    try:
        serve(sys.stdin.buffer, sys.stdout.buffer)
    except BrokenPipeError:
        os._exit(1)
