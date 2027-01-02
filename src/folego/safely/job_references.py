"""Optional, system-owned reference verifier. No commands or paths in the protocol."""
import os
import re
import socket
import stat
import struct
from pathlib import Path

SOCKET = Path("/run/folego-job-references.sock")


def _query(request, count):
    parent = SOCKET.parent.lstat()
    endpoint = SOCKET.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid or parent.st_mode & 0o022
            or not stat.S_ISSOCK(endpoint.st_mode) or endpoint.st_uid != os.getuid()
            or stat.S_IMODE(endpoint.st_mode) != 0o600):
        raise OSError("socket do verificador sem identidade comprovada")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(2)
        conn.connect(str(SOCKET))
        pid, uid, _ = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if (pid, uid) != (1, 0) or not os.path.samestat(endpoint, SOCKET.lstat()):
            raise OSError("verificador fora do systemd do sistema")
        conn.sendall(request)
        conn.shutdown(socket.SHUT_WR)
        data = bytearray()
        while len(data) <= count:
            part = conn.recv(count + 1 - len(data))
            if not part:
                break
            data.extend(part)
    return bytes(data)


def verified_free(batch):
    """A fresh connection for each check. Partial replies certify nothing."""
    if not 1 <= len(batch) <= 16:
        raise OSError("lote de referências fora do limite")
    request = bytearray([len(batch)])
    names = []
    for run, proof in batch:
        sid = proof[0]["session"]
        if (type(sid) is not int or not 1 < sid <= 2147483647
                or not re.fullmatch(r"run-[a-z0-9_]{8}", run.name)):
            raise OSError("identidade de execução inválida")
        names.append(run.name)
        request.extend(struct.pack("!I12s", sid, run.name.encode("ascii")))
    try:
        reply = _query(request, len(batch))
    except OSError as exc:
        raise OSError("leitura de processos protegida e verificador indisponível; preservar") from exc
    if len(reply) != len(names) or any(bit not in (0, 1) for bit in reply):
        raise OSError("verificação de referências incompleta; preservar")
    return {name for name, busy in zip(names, reply, strict=True) if not busy}
