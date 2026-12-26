"""In-place migration of a private job root on Btrfs."""
import ctypes
import fcntl
import hashlib
import time
import os
import re
import stat
import struct
import uuid

from .atomicfile import fsync_dir

LAYOUT = ".layout.json"
MAX_STORES = 4
STORE_PREFIX = ".runs-"
BTRFS_IOC_FS_INFO = 0x8400941F
AT_EMPTY_PATH = 0x1000
AT_HANDLE_FID = 0x200


def btrfs_identity(path):
    """Filesystem UUID and kernel file handle (subvolume, inode, generation)."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = bytearray(1024)
        fcntl.ioctl(fd, BTRFS_IOC_FS_INFO, info)
        handle = ctypes.create_string_buffer(136)
        struct.pack_into("=I", handle, 0, 128)
        mount_id = ctypes.c_int()
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.name_to_handle_at(fd, b"", handle, ctypes.byref(mount_id), AT_EMPTY_PATH | AT_HANDLE_FID):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error), str(path))
        length, kind = struct.unpack_from("=Ii", handle)
        if kind != 0x4D or length != 20 or not any(info[16:32]):
            raise OSError("identidade persistente Btrfs não comprovada")
        return {"fsid": bytes(info[16:32]).hex(), "handle": handle.raw[8:28].hex()}
    finally:
        os.close(fd)


def _store_identity(path, root_identity):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise OSError("diretório de execução sem propriedade/permissões privadas")
    identity = btrfs_identity(path)
    # Bytes 8–15 of the file handle identify the subvolume.
    if identity["fsid"] != root_identity["fsid"] or identity["handle"][16:32] != root_identity["handle"][16:32]:
        raise OSError("diretório de execução em outro subvolume Btrfs")
    return identity


def read_layout(root):
    from ..actions.accessibility import read_object

    value = read_object(root / LAYOUT)
    if value is None:
        return None
    if (not isinstance(value.get("operation_id"), str)
            or not re.fullmatch(r"[0-9a-f]{32}", value["operation_id"])
            or value.get("state") not in ("prepared", "active")
            or value.get("root") != str(root) or value.get("uid") != os.getuid()
            or value.get("root_identity") != btrfs_identity(root)):
        raise OSError("layout de temporários sem identidade comprovada")
    store = root / (STORE_PREFIX + value["operation_id"])
    if value["state"] == "active" and _store_identity(store, value["root_identity"]) != value.get("store_identity"):
        raise OSError("identidade do diretório de execução mudou")
    previous = value.get("previous", [])
    if not isinstance(previous, list) or len(previous) >= MAX_STORES:
        raise OSError("histórico de áreas inválido")
    names = {store.name}
    for item in previous:
        if (not isinstance(item, dict) or not isinstance(item.get("id"), str)
                or not re.fullmatch(r"[0-9a-f]{32}", item["id"])):
            raise OSError("recibo de área anterior inválido")
        old = root / (STORE_PREFIX + item["id"])
        if old.name in names or _store_identity(old, value["root_identity"]) != item.get("identity"):
            raise OSError("identidade de área anterior mudou")
        names.add(old.name)
    _cold_inventory(root, value, names)
    return value


def _digest(areas):
    digest = hashlib.sha256()
    for path, identity in sorted(areas.items()):
        digest.update((path.name + identity["fsid"] + identity["handle"]).encode())
    return digest.hexdigest()


def _cold_inventory(root, value, names=None):
    """Verify closed generations without rereading every historical receipt."""
    if names is None:
        names = {STORE_PREFIX + value["operation_id"]}
        names.update(STORE_PREFIX + item["id"] for item in value.get("previous", []))
    cold = {}
    deadline = time.monotonic() + 1
    with os.scandir(root) as entries:
        for entry in entries:
            if time.monotonic() > deadline:
                raise OSError("inventário da raiz excede orçamento")
            if entry.name.startswith(STORE_PREFIX) and entry.name not in names:
                path = root / entry.name
                if not re.fullmatch(r"[0-9a-f]{32}", entry.name[len(STORE_PREFIX):]):
                    raise OSError("área de execução desconhecida")
                cold[path] = _store_identity(path, value["root_identity"])
    if value.get("closed_digest", _digest({})) != _digest(cold):
        raise OSError("inventário da raiz divergente; revisar áreas de execução")
    return cold


def closed_stores(root):
    layout = read_layout(root)
    return sorted(_cold_inventory(root, layout)) if layout else []


def stores_for(root):
    value = read_layout(root)
    if value is None:
        return [root]
    if value["state"] != "active":
        raise OSError(f"migração de temporários pendente em {root}; retome jobs migrate")
    return [root / (STORE_PREFIX + item["id"]) for item in value.get("previous", [])] + [
        root / (STORE_PREFIX + value["operation_id"])]


def retire(root, store, inactive, *, rotate):
    """Under the root lock, journal a new allocation area without relocating any job."""
    from ..actions.accessibility import save_object

    value = read_layout(root)
    if not value or value["state"] != "active" or store != root / (STORE_PREFIX + value["operation_id"]):
        raise OSError("área de execução mudou")
    cold = _cold_inventory(root, value)
    pending = []
    previous = list(value.get("previous", []))
    if rotate:
        previous.append({"id": value["operation_id"], "identity": value.pop("store_identity")})
    for item in previous:
        path = root / (STORE_PREFIX + item["id"])
        if path in inactive:
            cold[path] = item["identity"]
        else:
            pending.append(item)
    if len(pending) >= MAX_STORES:
        raise OSError("rotação de temporários sem área disponível")
    value.update(previous=pending, closed_digest=_digest(cold))
    if rotate:
        value.update(operation_id=uuid.uuid4().hex, state="prepared")
    save_object(root / LAYOUT, value)
    if rotate:
        activate(root)
    return store_for(root)


def store_for(root):
    return stores_for(root)[-1]


def activate(root):
    """Called under the legacy root lock. Resume only the journal's empty store."""
    from ..actions.accessibility import save_object

    value = read_layout(root)
    if value is None:
        value = {"schema": 1, "operation_id": uuid.uuid4().hex, "root": str(root), "uid": os.getuid(),
                 "root_identity": btrfs_identity(root), "state": "prepared"}
        save_object(root / LAYOUT, value)
    if value["state"] == "active":
        return value

    store = root / (STORE_PREFIX + value["operation_id"])
    store.mkdir(mode=0o700, exist_ok=True)
    identity = _store_identity(store, value["root_identity"])
    with os.scandir(store) as entries:
        if next(entries, None) is not None:
            raise OSError("migração pendente com conteúdo; revisar e preservar")
    fsync_dir(root)
    if read_layout(root) != value or _store_identity(store, value["root_identity"]) != identity:
        raise OSError("migração mudou durante a verificação")
    value.update(state="active", store_identity=identity)
    save_object(root / LAYOUT, value)
    return value
