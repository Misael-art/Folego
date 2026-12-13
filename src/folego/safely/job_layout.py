"""In-place migration of a private job root on Btrfs."""
import ctypes
import fcntl
import os
import re
import stat
import struct
import uuid

from .atomicfile import fsync_dir

LAYOUT = ".layout.json"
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
    return value


def store_for(root):
    value = read_layout(root)
    if value is None:
        return root
    if value["state"] != "active":
        raise OSError(f"migração de temporários pendente em {root}; retome jobs migrate")
    return root / (STORE_PREFIX + value["operation_id"])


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
