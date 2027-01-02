"""GRUB output from BigLinux/Manjaro's 10_linux. No shell or config evaluation."""
from dataclasses import dataclass
import re
import shlex


class Unproven(ValueError):
    """A missing precondition or an ambiguous postcondition."""


@dataclass(frozen=True)
class Entry:
    selector: str
    image: str
    initrd: str
    root: tuple[str, ...]
    prefix: str
    microcode: tuple[str, ...]


def environment(text):
    env = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if not sep or key in env or not re.fullmatch(r"[a-zA-Z_]\w*", key):
            raise Unproven("Ambiente do GRUB ilegível.")
        env[key] = value
    if any(env.get(k) for k in ("next_entry", "prev_saved_entry", "boot_once", "recordfail", "fallback")):
        raise Unproven("Há outra inicialização pendente no GRUB.")
    return env.get("saved_entry", "")


def _id(header):
    match = re.search(r"(?:\$menuentry_id_option|--id)\s+'(gnulinux-[a-zA-Z0-9._+ -]{1,178})'", header)
    return match[1] if match else ""


def _entry(body, header, prefix):
    """An advanced ID alone does not prove either the image or its initrd."""
    name = _id(header)
    if not name or not (name.startswith("gnulinux-simple-") or "-advanced-" in name):
        return None
    kernel, initrd = [], []
    for line in body:
        if re.match(r"^\s*(linux|initrd)(efi)?\s+", line):
            tokens = shlex.split(line.strip(), comments=True)
            (kernel if tokens[0].startswith("linux") else initrd).append(tokens[1:])
    if len(kernel) != 1 or len(initrd) != 1 or not kernel[0] or not initrd[0]:
        return None
    path, *args = kernel[0]
    base, slash, image = path.rpartition("/")
    if not slash or not re.fullmatch(r"(?:/[a-zA-Z0-9_@.+-]+)*", base) or ".." in base.split("/"):
        return None
    target = "initramfs-" + image.removeprefix("vmlinuz-") + ".img"
    if (not image.startswith("vmlinuz-") or initrd[0][-1] != base + "/" + target
            or any(not re.fullmatch(re.escape(base) + r"/(?:amd|intel)-ucode\.img", p)
                   for p in initrd[0][:-1])):
        return None
    roots = tuple(sorted(arg for arg in args if arg.startswith(("root=", "rootflags="))))
    if sum(arg.startswith("root=") for arg in roots) != 1:
        return None
    return Entry(prefix + name, image, target, roots, base,
                 tuple(p.rsplit("/", 1)[1] for p in initrd[0][:-1]))


def menu(text, image, release):
    """Require a single local non-recovery entry inside the real Linux submenu."""
    if (not re.search(r"(?m)^[ \t]*load_env[ \t]*$", text)
            or not re.search(r'(?m)^[ \t]*menuentry_id_option="--id"\s*$', text)):
        raise Unproven("GRUB sem leitura comprovada do ambiente.")
    defaults = re.findall(r"(?m)^[ \t]*set default=(.+?)[ \t]*$", text)
    saved = '"${saved_entry}"'
    if defaults.count(saved) != 1 or any(d not in (saved, '"${next_entry}"') for d in defaults):
        raise Unproven("GRUB sem padrão salvo inequívoco.")
    first = "### BEGIN /etc/grub.d/10_linux ###"
    last = "### END /etc/grub.d/10_linux ###"
    if text.count(first) != 1 or text.count(last) != 1 or text.index(first) >= text.index(last):
        raise Unproven("Seção Linux do GRUB não reconhecida.")
    lines = text.split(first)[1].split(last)[0].splitlines()
    matches, simple = [], []
    parent = ""
    first_id = next((_id(line) for line in text.splitlines()
                     if line.startswith(("menuentry ", "submenu "))), "")
    for n, line in enumerate(lines):
        stripped = line.lstrip()
        if parent and line.rstrip() == "}":
            parent = ""
        if stripped.startswith("submenu "):
            if parent or not re.fullmatch(r"gnulinux-advanced-[a-zA-Z0-9._+-]+", _id(line)):
                raise Unproven("Submenu do Linux ambíguo.")
            parent = _id(line)
        if not stripped.startswith("menuentry ") or not stripped.rstrip().endswith("{"):
            continue
        indent = line[:len(line)-len(stripped)]
        if bool(indent) != bool(parent):
            continue
        end = next((k for k in range(n+1, len(lines)) if lines[k].rstrip() == indent + "}"), None)
        if end is None:
            raise Unproven("Entrada incompleta no GRUB.")
        entry = _entry(lines[n+1:end], line, (parent + ">") if parent else "")
        if entry and entry.image == image:
            if not parent and entry.selector == first_id and first_id.startswith("gnulinux-simple-"):
                simple.append(entry)
            elif parent and re.fullmatch(r"gnulinux-" + re.escape(release) + r"(?: x64)?-advanced-"
                              + re.escape(parent.removeprefix("gnulinux-advanced-")), _id(line)):
                matches.append(entry)
    if len(matches) != 1 or len(simple) > 1:
        raise Unproven("Não há uma entrada avançada única com imagem, versão e initramfs válidos.")
    entry = matches[0]
    for selector in entry.selector.split(">"):
        if sum(_id(line) == selector for line in text.splitlines()
               if line.lstrip().startswith(("menuentry ", "submenu "))) != 1:
            raise Unproven("ID do GRUB repetido.")
    if simple and (simple[0].root != entry.root or simple[0].prefix != entry.prefix):
        raise Unproven("A primeira entrada não usa a mesma raiz.")
    return entry, simple[0].selector if simple else ""


def pair(text, fallback_image, fallback_release, target_image, target_release):
    before, _ = menu(text, fallback_image, fallback_release)
    after, _ = menu(text, target_image, target_release)
    if (before.selector == after.selector or before.root != after.root
            or before.prefix != after.prefix or before.image == after.image
            or before.microcode != after.microcode):
        raise Unproven("Raiz, diretório ou imagens do GRUB incompatíveis.")
    return before, after
