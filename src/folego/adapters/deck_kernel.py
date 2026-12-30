"""Bounded BigLinux observations and the fixed commands used by the Deck assistant.

No user-supplied binary, package, path, boot command line or shell script can
be elevated. Only the unprivileged decision layer owns the opt-in and ledger.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from .. import paths
from ..core import deck_driver, deck_grub, sysfs
from ..core.cpu_frequency import jupiter_floor
from ..core.deck_grub import Unproven
from ..core.host_guard import thermal_guard
from ..core.sessions import read_boot_id
from ..core.snapshot import OK
from .accessibility import bounded_command, bounded_read, present

REPO, PACKAGE, VERSION = "biglinux-stable", "linux-big73", "7.3.11-10"
RELEASE = VERSION + "-big"
TARGET = REPO + "/" + PACKAGE + "=" + VERSION
IMAGE = "vmlinuz-" + PACKAGE
FILE = PACKAGE + "-" + VERSION + "-x86_64.pkg.tar.zst"
SHA256 = "c3abd9b12122ccfb2bc43316173e66cd4dd892d8497181a186e7b452978dc106"
SIZE = 157_577_123
SERVER = "https://packages.biglinux.com.br/biglinux-stable/x86_64"
CACHE = Path("/var/cache/pacman/pkg")
MODULES = Path("/usr/lib/modules")
BOOT = Path("/boot")
CFG = BOOT / "grub/grub.cfg"
ENV = BOOT / "grub/grubenv"
DB = Path("/var/lib/pacman")
TOOLS = Path("/usr/bin")
SAFE_ENV = {"PATH": "/usr/bin", "LC_ALL": "C"}
SECURE_BOOT = Path("/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c")
MANUAL = (f"Baixe o pacote assinado pelo Pacman em {CACHE} com "
          f"sudo pacman -Sw {TARGET} ou escolha uma rede com exceção nas opções do Fôlego. "
          "Em seguida, revise novamente.")
STALE = ("O catálogo precisa oferecer a revisão conferida do canal estável. "
         "Revise a atualização completa do BigLinux separadamente. Não sincronize só os índices.")


def _require(ok, why):
    if not ok:
        raise Unproven(why)


def _trusted(path, *, directory=False, minimum=1, maximum=None):
    """Every component, including the parent of a future file, is protected."""
    _require(path.is_absolute() and ".." not in path.parts, "Caminho não reconhecido.")
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        kind = stat.S_ISDIR if directory or item != path else stat.S_ISREG
        _require(info.st_uid == 0 and not info.st_mode & 0o022 and kind(info.st_mode),
                 f"Origem ou permissões inseguras em {item}.")
    if not directory:
        _require(info.st_size >= minimum and (maximum is None or info.st_size <= maximum),
                 f"Tamanho inesperado em {path}.")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _tool(name):
    path = TOOLS / name
    # modinfo is the kmod multicall tool. Preserve argv[0].
    if name == "modinfo":
        _require(path.resolve(strict=True) == TOOLS / "kmod", "modinfo não reconhecido.")
        _trusted(TOOLS / "kmod")
    else:
        _trusted(path)
    return str(path)


def _command(name, args, admin):
    argv = [_tool(name), *map(str, args)]
    if admin:
        argv[:0] = [_tool("pkexec"), "--disable-internal-agent"]
    return argv


def _query(name, *args, admin=False, codes=(0,), limit=262144):
    result = bounded_command(_command(name, args, admin), timeout=120 if admin else 20,
                             max_bytes=limit, env=SAFE_ENV)
    if admin and result.returncode in (126, 127):
        raise Unproven("Autorização do Polkit cancelada ou indisponível.")
    _require(result.returncode in codes and "\ufffd" not in result.stdout,
             f"Não foi possível conferir {name}.")
    return result


def _write(name, *args):
    # Neither a time budget nor a GUI close may kill ALPM, its hooks or GRUB.
    code = subprocess.run(_command(name, args, True), env=SAFE_ENV, cwd="/",
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True).returncode
    _require(code == 0, f"{name} não confirmou a operação. Consulte o recibo antes de continuar.")


def _matches_database(package, version):
    reply = _query("pacman", "-Q", package, codes=(0, 1))
    if reply.returncode == 1 and reply.stderr.strip() == f"error: package '{package}' was not found":
        return False
    _require(not reply.stderr and reply.stdout.strip() == package + " " + version,
             f"Versão instalada de {package} divergente ou desconhecida.")
    return True


def _stable():
    _trusted(Path("/etc/pacman.conf"))
    _trusted(DB / "sync" / (REPO + ".db"))
    _trusted(CACHE, directory=True)
    paths_expected = {"RootDir = /", "DBPath = /var/lib/pacman/", "CacheDir = /var/cache/pacman/pkg/",
                      "Architecture = x86_64", "HookDir = /etc/pacman.d/hooks/"}
    settings = _query("pacman-conf", "--verbose", "RootDir", "DBPath", "CacheDir", "Architecture",
                      "HookDir", "XferCommand", "NoExtract").stdout.splitlines()
    _require(set(settings) == paths_expected, "Configuração do Pacman diferente da revisada.")
    sig = _query("pacman-conf", "-r", REPO, "SigLevel").stdout.splitlines()
    _require({s for s in sig if s.startswith("Package")} == {"PackageRequired", "PackageTrustedOnly"},
             "O repositório precisa exigir assinatura confiável dos pacotes.")
    _require(_query("pacman-conf", "-r", REPO, "Server").stdout.strip().rstrip("/") == SERVER,
             "A origem estável do BigLinux não foi confirmada.")
    for hook, exe in (("90-mkinitcpio-install", "/usr/share/libalpm/scripts/mkinitcpio install"),
                      ("99-update-grub", "/usr/bin/update-grub")):
        file = Path("/usr/share/libalpm/hooks") / (hook + ".hook")
        _trusted(file)
        lines = bounded_read(file).splitlines()
        _require(not present(Path("/etc/pacman.d/hooks") / file.name)
                 and {"Operation = Install", "Target = usr/lib/modules/*/vmlinuz",
                      "When = PostTransaction", "Exec = " + exe} <= set(lines),
                 "Os ganchos para gerar initramfs e GRUB não foram comprovados.")
    _trusted(Path("/usr/share/libalpm/scripts/mkinitcpio"))
    _tool("update-grub")


def _transaction():
    # --print resolves dependencies without synchronising databases or downloading.
    reply = _query("pacman", "-Sp", "--print-format", "%r|%n|%v|%a|%h|%f|%H|%R", TARGET, codes=(0, 1))
    _require(reply.returncode == 0 and not reply.stderr and len(reply.stdout.splitlines()) == 1, STALE)
    fields = reply.stdout.strip().split("|")
    _require(len(fields) == 8 and fields[:6] == [REPO, PACKAGE, VERSION, "x86_64", SHA256, FILE]
             and fields[6] in ("", "big-secureboot<1.3.0") and not fields[7],
             "A transação difere do pacote único revisado. " + STALE)
    if fields[6]:
        conflict = _query("pacman", "-T", fields[6], codes=(0, 127))
        _require(conflict.returncode == 127 and conflict.stdout.strip() == fields[6] and not conflict.stderr,
                 "Há conflito com o pacote de inicialização segura.")
    pending = _query("pacman", "-Qu", codes=(0, 1))
    _require(pending.returncode == 1 and not pending.stdout and not pending.stderr,
             "Há atualizações ou avisos pendentes. Revise a atualização completa do BigLinux separadamente.")


def _cached(*, verify=True):
    file = CACHE / FILE
    signature = CACHE / (FILE + ".sig")
    if not present(file):
        _require(not present(signature), "Cache incompleto. Confira o pacote e a assinatura.")
        return False
    identity = _trusted(file, minimum=SIZE, maximum=SIZE)
    # Pacman uses either the database signature or the detached one. The
    # BigLinux stable archive is distributed with a detached signature.
    if not present(signature):
        encoded = _query("pacman", "-Sp", "--print-format", "%g", TARGET).stdout.strip()
        _require(re.fullmatch(r"[a-zA-Z0-9+/=]{120,8192}", encoded),
                 "Assinatura do pacote ausente. Confira o cache com o Pacman.")
    else:
        _trusted(signature, minimum=80, maximum=16384)
    if not verify:
        return True
    with file.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    _require(identity == _trusted(file) and digest == SHA256, "O pacote em cache mudou ou tem SHA-256 divergente.")
    return True


def _network():
    reply = bounded_command([sys.executable, "-I", "-m", "folego", "downloads", "check", "--json"],
                            timeout=20, max_bytes=16384)
    data = json.loads(reply.stdout) if reply.returncode == 0 else None
    _require(isinstance(data, dict) and data.get("ok") is True and data.get("exempt") is True, MANUAL)


def _boot_chain():
    with SECURE_BOOT.open("rb") as f:
        secure = f.read(6)
    _require(len(secure) == 5 and secure[4] == 0,
             "O assistente exige Secure Boot já desativado e legível. A configuração foi preservada.")
    listing = _query("efibootmgr", "-v").stdout
    active = re.findall(r"(?m)^BootCurrent:\s*([0-9A-Fa-f]{4})$", listing)
    primary = re.findall(r"(?m)^BootOrder:\s*([0-9A-Fa-f]{4})(?:,|$)", listing)
    _require(len(active) == 1 and primary == active and "BootNext:" not in listing and
             re.search(r"(?im)^Boot" + active[0] + r"\*.*\\grubx64\.efi\b", listing),
             "O GRUB ativo e prioritário sem outro boot pendente não foi comprovado na UEFI.")
    defaults = Path("/etc/default/grub")
    _trusted(defaults)
    text = bounded_read(defaults)
    for key, pattern in (("GRUB_DEFAULT", "saved"), ("GRUB_TIMEOUT_STYLE", "menu"),
                         ("GRUB_TIMEOUT", "[1-9][0-9]*")):
        values = re.findall(r"(?m)^[ \t]*" + key + r"=(.*)$", text)
        _require(len(values) == 1 and re.fullmatch(r"""(["']?)""" + pattern + r"\1", values[0]),
                 "É preciso ter o GRUB configurado com padrão salvo e tempo para escolher o retorno.")
    _trusted(ENV, minimum=1024, maximum=1024)
    _trusted(CFG, maximum=1_048_576)
    _require(BOOT.stat().st_dev == Path("/").stat().st_dev, "Partição de boot separada exige revisão.")
    for name in ("pkexec", "grub-editenv", "grub-script-check", "lsinitcpio", "grep"):
        _tool(name)


def _fallback(release):
    match = re.fullmatch(r"(\d+)\.(\d+)\.\d+-\d+-MANJARO", release)
    _require(match, "A entrada de retorno precisa ser um kernel Manjaro identificado.")
    return "linux" + match[1] + match[2], "vmlinuz-" + match[1] + "." + match[2] + "-x86_64"


def _image(release):
    if release == RELEASE:
        name, image, version, label = PACKAGE, IMAGE, VERSION, PACKAGE
    else:
        name, image = _fallback(release)
        label, version = name + "-x86_64", release.removesuffix("-MANJARO")
    base = MODULES / release
    _require(_matches_database(name, version), f"O pacote {name} não está instalado.")
    for path, expected in ((base / "pkgbase", name), (BOOT / (label + ".kver"), release + " x64")):
        _trusted(path)
        _require(bounded_read(path, 128).strip() == expected, "Versão de boot diferente da esperada.")
    _trusted(base / "vmlinuz", minimum=1_048_576)
    _trusted(BOOT / image, minimum=1_048_576)
    _query("cmp", "-s", base / "vmlinuz", BOOT / image)
    initrd = BOOT / ("initramfs-" + image[8:] + ".img")
    _trusted(initrd, minimum=1_048_576, maximum=512 * 1_048_576)
    return image


def _drivers():
    for name, module in (("steamdeck", "mfd/steamdeck.ko.zst"),
                         ("steamdeck_hwmon", "hwmon/steamdeck-hwmon.ko.zst")):
        expected = MODULES / RELEASE / "kernel/drivers" / module
        _trusted(expected)
        where = _query("modinfo", "-k", RELEASE, "-F", "filename", name).stdout.strip()
        magic = _query("modinfo", "-k", RELEASE, "-F", "vermagic", name).stdout
        _require(Path(where).resolve(strict=True) == expected and magic.startswith(RELEASE + " "),
                 f"O módulo {name} não foi comprovado para {RELEASE}.")


def _initrd(release, menu_entry):
    path = BOOT / menu_entry.initrd
    # No extraction. stdout contains only a private list of member names.
    reply = _query("lsinitcpio", "--list", path, admin=not os.access(path, os.R_OK), limit=4*1024**2)
    module = r"^(?:\./)?(?:usr/)?lib/modules/([^/]+)/.+\.ko(?:\.[a-z0-9]+)?$"
    versions = set(re.findall(module, reply.stdout, re.MULTILINE))
    _require(versions == {release} and re.search(r"(?m)^(?:\./)?init$", reply.stdout),
             f"Não foi possível confirmar o conteúdo do initramfs de {release}.")
    for image in menu_entry.microcode:
        _trusted(BOOT / image)
    mount = _query("findmnt", "-nro", "UUID,FSROOT", "-T", "/").stdout.split()
    _require(len(mount) == 2 and ("root=UUID=" + mount[0]) in menu_entry.root and
             menu_entry.prefix == mount[1].rstrip("/") + "/boot", "Raiz do GRUB divergente.")
    if mount[1] != "/":
        _require(any(arg in ("rootflags=subvol=" + mount[1], "rootflags=subvol=" + mount[1].lstrip("/"))
                     for arg in menu_entry.root), "Subvolume do GRUB divergente.")


def _menu():
    stamp = _trusted(CFG, maximum=1_048_576)
    admin = not os.access(CFG, os.R_OK)
    _query("grub-script-check", CFG, admin=admin)
    # Never persist grub.cfg (credentials, UUIDs, other OSes, boot arguments).
    pattern = (r"^(### (BEGIN|END) /etc/grub.d/10_linux ###|[[:blank:]]*(menuentry |submenu |"
               r"menuentry_id_option=|set default=|load_env|linux(efi)?[[:blank:]]|initrd(efi)?[[:blank:]]|[}]))")
    text = _query("grep", "-E", pattern, CFG, admin=admin, limit=1_048_576).stdout
    _require(stamp == _trusted(CFG), "O menu mudou durante a verificação.")
    return text


def _power():
    source, quality = sysfs.read_external_power(Path("/sys"))
    pack, health = sysfs.read_battery(Path("/sys"))
    _require(source is True and quality.status == OK and health.status == OK
             and pack and pack.status != "Discharging" and pack.percent >= 40,
             "Conecte uma fonte estável e aguarde pelo menos 40% de bateria sem descarga.")


def _margin():
    root = Path("/sys")
    clocks = sysfs.cpu_frequencies(root, 8)
    _require(clocks and not jupiter_floor(clocks), "Aguarde a CPU do Deck sair da limitação.")
    temperature, sensor = sysfs.read_temperature(root)
    passive, _ = sysfs.read_thermal_trips(root, sensor)
    _require(thermal_guard(temperature, passive, jupiter=True)["band"] == "normal",
             "Aguarde temperatura estável com margem verificada.")


def _space():
    for path in (BOOT, CACHE, MODULES):
        fs = os.statvfs(path)
        _require(not fs.f_flag & os.ST_RDONLY and fs.f_bavail * fs.f_frsize >= 12 * 1024**3,
                 f"É preciso ter 12 GiB livres em {path} para a operação e a reserva.")


def _available():
    _require(not present(DB / "db.lck"), "O Pacman está ocupado ou bloqueado. Preserve a trava.")
    if present(Path("/var/lib/dkms")):
        _require(not any(Path("/var/lib/dkms").iterdir()), "Há componentes DKMS para revisar manualmente.")
    _require(not any(present(p) for p in (
        MODULES / RELEASE, BOOT / IMAGE, BOOT / ("initramfs-" + PACKAGE + ".img"),
        BOOT / (PACKAGE + ".kver"), Path("/etc/mkinitcpio.d") / (PACKAGE + ".preset"))),
        "Arquivos do kernel de destino já existem sem confirmação do pacote. Revise a instalação.")


@dataclass(frozen=True)
class Request:
    boot: str
    model: str
    running: str
    fallback: str
    operation: str
    download: bool
    target: str = TARGET
    digest: str = SHA256


def _platform():
    _require(os.geteuid() != 0 and os.uname().machine == "x86_64"
             and paths.proc_root() == "/proc" and paths.sys_root() == "/sys",
             "Use o Fôlego sem privilégios, no próprio host x86_64.")
    distro = Path("/usr/lib/os-release")
    _trusted(distro)
    _require(Path("/etc/os-release").resolve(strict=True) == distro
             and re.findall(r"(?m)^ID=(.*)$", bounded_read(distro)) in (["biglinux"], ['"biglinux"']),
             "Instalação disponível apenas no BigLinux identificado.")
    _require(not present(DB / "db.lck"), "O Pacman está ocupado ou bloqueado. Preserve a trava.")


class BigLinux:
    """One implementation for the UI and CLI. No mutator is called by status/plan."""
    def detect(self):
        return deck_driver.detect()

    def notes(self):
        # This check is explicitly opened by the user. No refresh or elevated read.
        try:
            _platform()
        except (OSError, ValueError):
            yield "Manutenção indisponível neste host ou o Pacman está em uso."
            return
        try:
            _power()
        except (OSError, ValueError):
            yield "Aguarde alimentação externa com pelo menos 40% de bateria sem descarga."
        try:
            _margin()
        except (OSError, ValueError):
            yield "A CPU e a temperatura precisam sair da faixa de proteção antes da manutenção."
        try:
            if _matches_database(PACKAGE, VERSION):
                yield "Pacote já instalado. Confira os módulos e a seleção no GRUB."
                return
            listing = _query("pacman", "-Si", REPO + "/" + PACKAGE).stdout
            version = re.findall(r"(?m)^Version[ \t]*:[ \t]+([0-9.-]{1,32})$", listing)
            if version != [VERSION]:
                yield (f"Catálogo local · {version[0]}. " if len(version) == 1 else "") + STALE
                return
            yield f"{SIZE} bytes. {SERVER}/{FILE}\nSHA-256 {SHA256}\n" + MANUAL
        except (OSError, ValueError, subprocess.SubprocessError):
            yield "Pacote instalado ou catálogo local sem confirmação."

    def eligible(self, fallback):
        _platform()
        driver = self.detect()
        _require(driver.model in ("Jupiter", "Galileo") and (fallback or driver.state == "missing"),
                 driver.message)
        _power()
        _margin()

    def verify_cache(self):
        _require(_cached(), MANUAL)

    def check(self, request):
        _platform()
        driver = self.detect()
        _require(request.boot and request.boot == read_boot_id() and request.model == driver.model
                 and driver.model in ("Jupiter", "Galileo") and driver.release == request.running
                 and request.target == TARGET and request.digest == SHA256,
                 "O host mudou. Revise novamente.")
        _fallback(request.fallback)
        if request.operation == "restore":
            _require(request.running in (request.fallback, RELEASE), "Outro kernel está ativo.")
        else:
            _require(driver.state == "missing" and request.running == request.fallback,
                     "O suporte ausente ao controlador não foi comprovado.")
        _power()
        _margin()
        _boot_chain()

    def prepare(self, fallback=None):
        driver = self.detect()
        _platform()
        if fallback is None:
            _require(driver.state == "missing", driver.message)
            fallback = driver.release
            operation = "select" if _matches_database(PACKAGE, VERSION) else "install"
        else:
            operation = "restore"
        request = Request(read_boot_id(), driver.model, driver.release, fallback, operation, False)
        self.check(request)
        _image(fallback)
        if operation == "select":
            _image(RELEASE)
            _drivers()
        if operation == "install":
            self.preinstall(request)
            if not _cached(verify=False):
                _network()
                return Request(request.boot, request.model, request.running, fallback, operation, True)
        return request

    def preinstall(self, request):
        self.check(request)
        _require(request.operation == "install" and not _matches_database(PACKAGE, VERSION),
                 "Reinstalação não autorizada.")
        _space()
        _available()
        _stable()
        _transaction()
        _tool("unshare")

    def download(self, request):
        self.preinstall(request)
        _require(request.download and not _cached(), "O plano de download mudou.")
        _network()
        _write("pacman", "-Sw", "--needed", "--noconfirm", TARGET)

    def install(self, request, fallback_selector, menu_stamp):
        self.preinstall(request)
        _require(_cached(), MANUAL)
        self.check(request)
        _require(self.saved() == fallback_selector and _trusted(CFG) == menu_stamp,
                 "A entrada de retorno mudou antes da instalação.")
        _power()
        _margin()
        # Offline package installation with the repo's mandatory signature policy.
        _write("unshare", "--net", "--", _tool("pacman"), "-S", "--needed", "--noconfirm", TARGET)

    def saved(self):
        _trusted(ENV, minimum=1024, maximum=1024)
        # Btrfs can place the real environment in a reserved block on the device.
        # Reading the /boot file alone may report a misleading empty selection.
        result = _query("grub-editenv", ENV, "list", admin=True, limit=16384)
        _require(not result.stderr.strip(), "Ambiente ativo do GRUB incompleto ou ilegível.")
        return deck_grub.environment(result.stdout)

    def entries(self, request, *, both):
        self.check(request)
        image = _image(request.fallback)
        if both:
            _image(RELEASE)
            _drivers()
        stamp = _trusted(CFG)
        text = _menu()
        old, simple = deck_grub.menu(text, image, request.fallback)
        _initrd(request.fallback, old)
        target = None
        if both:
            _, candidate = deck_grub.pair(text, image, request.fallback, IMAGE, RELEASE)
            _initrd(RELEASE, candidate)
            target = candidate.selector
        # Revalidate the menu before saving any selector.
        _require(_trusted(CFG) == stamp, "O menu mudou durante a leitura do initramfs.")
        return old.selector, simple, target, stamp

    def choose(self, request, expected, selector, menu_stamp):
        self.check(request)
        _require(_trusted(CFG) == menu_stamp and self.saved() == expected
                 and re.fullmatch(r"gnulinux-advanced-[a-zA-Z0-9._+-]+>gnulinux-[a-zA-Z0-9._+ -]+", selector),
                 "O GRUB mudou antes de definir a entrada. Verifique a seleção.")
        _require(_trusted(CFG) == menu_stamp, "O menu do GRUB mudou antes da gravação.")
        _power()
        _margin()
        # Change just saved_entry, never clear next_entry or edit grub.cfg.
        _write("grub-editenv", ENV, "set", "saved_entry=" + selector)
        _require(self.saved() == selector and _trusted(CFG) == menu_stamp,
                 "O padrão do GRUB não foi confirmado. Não reinicie até revisar.")
