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
import selectors
import stat
import subprocess
import sys
import time

from .. import paths, shortcuts
from ..core import deck_driver, deck_grub, sysfs
from ..core.cpu_frequency import jupiter_floor
from ..core.deck_grub import Unproven
from ..core.host_guard import thermal_guard
from ..core.sessions import read_boot_id
from ..core.snapshot import OK
from . import deck_kernel_root as root_side
from .accessibility import bounded_command, bounded_read, observation_clock, present
from .deck_kernel_root import FILE, PACKAGE, SHA256, SIZE, VERSION

REPO = "biglinux-stable"
RELEASE = VERSION + "-big"
TARGET = REPO + "/" + PACKAGE + "=" + VERSION
IMAGE = "vmlinuz-" + PACKAGE
SERVER = "https://packages.biglinux.com.br/biglinux-stable/x86_64"
URL = SERVER + "/" + FILE
CACHE = Path(root_side.CACHE)
MODULES = Path("/usr/lib/modules")
BOOT = Path("/boot")
CFG = Path(root_side.CFG)
ENV = Path(root_side.ENV)
DB = Path("/var/lib/pacman")
TOOLS = Path("/usr/bin")
SAFE_ENV = {"PATH": "/usr/bin", "LC_ALL": "C"}
SECURE_BOOT = Path("/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c")
MANUAL = (f"Baixe pelo navegador, sem mudar o nome, e revise novamente. {URL} · {SIZE / 1e6:.0f} MB. "
          "O Fôlego procura o arquivo na pasta de downloads e confere tamanho, SHA-256 e assinatura. "
          "Como alternativa, marque esta rede como exceção em Opções.")
# Modules an initramfs needs before it can reach the root device of a Deck.
STORAGE = {"nvme": ("nvme",), "mmcblk": ("mmc_block", "sdhci_pci")}
AUTHENTICATION = 300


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


def _query(name, *args, codes=(0,), limit=262144, timeout=20):
    result = bounded_command([_tool(name), *map(str, args)], timeout=timeout, max_bytes=limit, env=SAFE_ENV)
    _require(result.returncode in codes and "\ufffd" not in result.stdout,
             f"Não foi possível conferir {name}.")
    return result


class Admin:
    """One Polkit authentication for the fixed verbs of deck_kernel_root."""
    def __init__(self):
        self._proc = None
        self._pending = b""

    def open(self):
        if self._proc:
            return
        _trusted(Path("/usr/bin/python3").resolve(strict=True))
        source = bounded_read(root_side.__file__)
        env = dict(SAFE_ENV)
        if language := os.environ.get("LANG"):
            env["LANG"] = language
        self._proc = subprocess.Popen(
            [_tool("pkexec"), "--disable-internal-agent", "/usr/bin/python3", "-I", "-S", "-c", source],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, cwd="/",
            start_new_session=True)
        try:
            _require(self._reply(AUTHENTICATION) == {"ready": True}, "")
        except (OSError, ValueError, subprocess.SubprocessError):
            self.close()
            raise Unproven("Autorização do Polkit cancelada, vencida ou indisponível.") from None

    def _reply(self, timeout):
        """No deadline (None) for a write. End of file never means success."""
        deadline = None if timeout is None else observation_clock() + timeout
        with selectors.DefaultSelector() as selector:
            selector.register(self._proc.stdout, selectors.EVENT_READ)
            while b"\n" not in self._pending:
                left = None if deadline is None else deadline - observation_clock()
                _require(left is None or left > 0, "A conferência administrativa excedeu o prazo.")
                if not selector.select(left):
                    continue
                block = os.read(self._proc.stdout.fileno(), 65536)
                _require(block and len(self._pending) <= 8 * 1024**2,
                         "A etapa administrativa terminou sem resposta.")
                self._pending += block
        line, _, self._pending = self._pending.partition(b"\n")
        return json.loads(line)

    def _ask(self, verb, arg, timeout):
        self.open()
        try:
            self._proc.stdin.write(json.dumps({"verb": verb, "arg": arg}).encode() + b"\n")
            self._proc.stdin.flush()
            reply = self._reply(timeout)
        except (OSError, ValueError):
            self.close()  # A late answer must never be taken for the next one.
            raise
        _require(isinstance(reply, dict) and set(reply) == {"code", "out", "err"}
                 and type(reply["code"]) is int and isinstance(reply["out"], str)
                 and isinstance(reply["err"], str), "Resposta administrativa incompleta.")
        return reply

    def read(self, verb, arg=None):
        reply = self._ask(verb, arg, 90)
        _require(reply["code"] == 0 and "\ufffd" not in reply["out"],
                 f"Não foi possível conferir {arg or verb} com o Polkit.")
        return reply

    def write(self, verb, arg=None):
        # Neither a time budget nor a GUI close may kill ALPM, its hooks or GRUB.
        reply = self._ask(verb, arg, None)
        if reply["code"] != 0:
            lines = [x.strip() for x in reply["err"].splitlines() if x.strip()]
            raise Unproven(f"A etapa {verb} não foi confirmada. " + (lines[-1][:300] if lines else ""))

    def close(self):
        proc, self._proc, self._pending = self._proc, None, b""
        if not proc:
            return
        for stream in (proc.stdin, proc.stdout):
            try:
                stream.close()
            except OSError:
                pass
        try:
            proc.wait(timeout=5)  # End of input asks the helper to finish by itself.
        except subprocess.TimeoutExpired:
            pass


def _matches_database(package, version):
    reply = _query("pacman", "-Q", package, codes=(0, 1))
    if reply.returncode == 1 and reply.stderr.strip() == f"error: package '{package}' was not found":
        return False
    _require(not reply.stderr and reply.stdout.strip() == package + " " + version,
             f"Versão instalada de {package} divergente ou desconhecida.")
    return True


def _stable():
    _trusted(Path("/etc/pacman.conf"))
    _trusted(CACHE, directory=True)
    paths_expected = {"RootDir = /", "DBPath = /var/lib/pacman/", "CacheDir = /var/cache/pacman/pkg/",
                      "Architecture = x86_64", "HookDir = /etc/pacman.d/hooks/"}
    settings = _query("pacman-conf", "--verbose", "RootDir", "DBPath", "CacheDir", "Architecture",
                      "HookDir", "XferCommand", "NoExtract").stdout.splitlines()
    _require(set(settings) == paths_expected, "Configuração do Pacman diferente da revisada.")
    # A detached signature is mandatory here. ALPM refuses an invalid or untrusted one.
    sig = _query("pacman-conf", "LocalFileSigLevel").stdout.split()
    _require("PackageTrustedOnly" in sig and {"PackageOptional", "PackageRequired"} & set(sig),
             "O Pacman precisa verificar a assinatura de pacotes locais.")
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


def _requirements():
    """The kernel adds files of its own. Index refresh and other upgrades are not needed."""
    _query("pacman", "-T", "coreutils", "initramfs", "kmod")
    conflict = _query("pacman", "-T", "big-secureboot<1.3.0", codes=(0, 127))
    _require(conflict.returncode == 127 and conflict.stdout.strip() == "big-secureboot<1.3.0"
             and not conflict.stderr, "Há conflito com o pacote de inicialização segura.")


def _transaction(file):
    # Reads the signed file and resolves it against the installed packages. Changes nothing.
    reply = _query("pacman", "-Up", "--print-format", "%n|%v|%a", file, codes=(0, 1),
                   timeout=180)
    _require(reply.returncode == 0 and not reply.stderr.strip()
             and reply.stdout.splitlines() == ["|".join((PACKAGE, VERSION, "x86_64"))],
             "O Pacman não confirmou o pacote único revisado, com assinatura confiável e sem outras mudanças.")


def _staging():
    return paths.data_dir() / "deck-kernel"


def _candidates():
    return (CACHE / FILE, _staging() / FILE, shortcuts.user_dir("DOWNLOAD", "Downloads") / FILE)


def _located():
    """A complete size only selects the file. verify_cache proves its content."""
    for file in _candidates():
        try:
            info = file.lstat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_size == SIZE:
            return file
    return None


def _verified():
    file = _located()
    if not file:
        return None
    with file.open("rb") as source:
        _require(hashlib.file_digest(source, "sha256").hexdigest() == SHA256,
                 f"O arquivo {file} tem SHA-256 divergente. Baixe-o novamente.")
    return file


def _fetch(url, target, low, high):
    """HTTPS only, as the user. A partial file never gets the final name."""
    part = target.with_name(target.name + ".part")
    part.unlink(missing_ok=True)
    code = subprocess.run([_tool("curl"), "--silent", "--fail", "--proto", "=https", "--max-redirs", "0",
                           "--connect-timeout", "30", "--speed-limit", "1024", "--speed-time", "60",
                           "--max-filesize", str(high), "--output", str(part), url],
                          env=SAFE_ENV, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True).returncode
    _require(code == 0 and low <= part.stat().st_size <= high,
             f"Download não concluído. {MANUAL}")
    os.replace(part, target)


def _signature(file):
    signature = file.with_name(FILE + ".sig")
    if not present(signature):
        _fetch(URL + ".sig", signature, *root_side.SIGNATURE)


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
    for name in ("pkexec", "grub-editenv", "grub-script-check", "lsinitcpio", "grep",
                 "unshare", "systemd-inhibit"):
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


def _storage():
    """The physical driver of the root device. An unrecognised layout is not assumed to boot."""
    source = _query("findmnt", "-nvo", "SOURCE", "-T", "/").stdout.strip()
    device = re.fullmatch(r"/dev/(nvme|mmcblk)\d+(?:n\d+)?p\d+", source)
    _require(device, "O disco raiz não usa um armazenamento do Deck reconhecido.")
    return STORAGE[device[1]]


def _initrd(admin, release, menu_entry):
    # No extraction. The reply contains only a private list of member names.
    listing = admin.read("initrd", menu_entry.initrd)["out"]
    module = r"^(?:\./)?(?:usr/)?lib/modules/([^/]+)/(?:.+/)?([^/]+)\.ko(?:\.[a-z0-9]+)?$"
    found = re.findall(module, listing, re.MULTILINE)
    _require({r for r, _ in found} == {release} and re.search(r"(?m)^(?:\./)?init$", listing),
             f"Não foi possível confirmar o conteúdo do initramfs de {release}.")
    builtin = bounded_read(MODULES / release / "modules.builtin", 1_048_576)
    ready = ({name.replace("-", "_") for _, name in found}
             | {Path(line).stem.replace("-", "_") for line in builtin.splitlines()})
    missing = [name for name in _storage() if name not in ready]
    _require(not missing, f"O initramfs de {release} não inclui {', '.join(missing)}, "
             "necessário para acessar o disco na inicialização.")
    for image in menu_entry.microcode:
        _trusted(BOOT / image)
    mount = _query("findmnt", "-nro", "UUID,FSROOT", "-T", "/").stdout.split()
    _require(len(mount) == 2 and ("root=UUID=" + mount[0]) in menu_entry.root and
             menu_entry.prefix == mount[1].rstrip("/") + "/boot", "Raiz do GRUB divergente.")
    if mount[1] != "/":
        _require(any(arg in ("rootflags=subvol=" + mount[1], "rootflags=subvol=" + mount[1].lstrip("/"))
                     for arg in menu_entry.root), "Subvolume do GRUB divergente.")


def _menu(admin):
    stamp = _trusted(CFG, maximum=1_048_576)
    admin.read("check")
    text = admin.read("menu")["out"]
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
    for wait in (1, 1, 0):  # One sample at the floor does not prove a limitation.
        clocks = sysfs.cpu_frequencies(root, 8)
        if clocks and not jupiter_floor(clocks):
            break
        time.sleep(wait)
    else:
        raise Unproven("Aguarde a CPU do Deck sair da limitação.")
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
    def __init__(self):
        self.admin = Admin()

    def authorize(self):
        self.admin.open()

    def close(self):
        self.admin.close()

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
            _requirements()
            file = _located()
            yield (f"Pacote encontrado em {file}. A revisão confere o SHA-256 {SHA256}." if file
                   else MANUAL + f"\nSHA-256 {SHA256}")
        except (OSError, ValueError, subprocess.SubprocessError):
            yield "Pacote instalado ou dependências do kernel sem confirmação."

    def eligible(self, fallback):
        _platform()
        driver = self.detect()
        _require(driver.model in ("Jupiter", "Galileo") and (fallback or driver.state == "missing"),
                 driver.message)
        _power()
        _margin()

    def verify_cache(self):
        file = _verified()
        _require(file, MANUAL)
        return file

    def package(self, request):
        """Prove content, signature and resolution while nothing has been written yet."""
        _stable()
        file = self.verify_cache()
        _signature(file)
        _transaction(file)

    def identity(self, request):
        """Enough to observe. A confirmation must not depend on the thermal margin."""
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
        _boot_chain()

    def check(self, request):
        self.identity(request)
        _power()
        _margin()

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
            if not _verified():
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
        _requirements()

    def download(self, request):
        self.preinstall(request)
        _require(request.download and not _located(), "O plano de download mudou.")
        _network()
        folder = _staging()
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        _fetch(URL, folder / FILE, SIZE, SIZE)

    def install(self, request, fallback_selector, menu_stamp):
        self.preinstall(request)
        file = self.verify_cache()
        _require(self.saved() == fallback_selector and _trusted(CFG) == menu_stamp,
                 "A entrada de retorno mudou antes da instalação.")
        # Root hashes the bytes it stores. Later changes to the user's copy have no effect.
        self.admin.write("stage", str(file))
        self.admin.write("install")

    def saved(self):
        _trusted(ENV, minimum=1024, maximum=1024)
        # Btrfs can place the real environment in a reserved block on the device.
        # Reading the /boot file alone may report a misleading empty selection.
        result = self.admin.read("environment")
        _require(not result["err"].strip(), "Ambiente ativo do GRUB incompleto ou ilegível.")
        return deck_grub.environment(result["out"])

    def entries(self, request, *, both):
        self.identity(request)
        image = _image(request.fallback)
        if both:
            _image(RELEASE)
            _drivers()
        stamp = _trusted(CFG)
        text = _menu(self.admin)
        old, simple = deck_grub.menu(text, image, request.fallback)
        _initrd(self.admin, request.fallback, old)
        target = None
        if both:
            _, candidate = deck_grub.pair(text, image, request.fallback, IMAGE, RELEASE)
            _initrd(self.admin, RELEASE, candidate)
            target = candidate.selector
        # Revalidate the menu before saving any selector.
        _require(_trusted(CFG) == stamp, "O menu mudou durante a leitura do initramfs.")
        return old.selector, simple, target, stamp

    def choose(self, request, expected, selector, menu_stamp):
        self.check(request)
        _require(_trusted(CFG) == menu_stamp and self.saved() == expected
                 and re.fullmatch(root_side.SELECTOR, selector),
                 "O GRUB mudou antes de definir a entrada. Verifique a seleção.")
        # Change just saved_entry, never clear next_entry or edit grub.cfg.
        self.admin.write("select", selector)
        _require(self.saved() == selector and _trusted(CFG) == menu_stamp,
                 "O padrão do GRUB não foi confirmado. Não reinicie até revisar.")
