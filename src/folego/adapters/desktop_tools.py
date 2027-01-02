"""Explicit desktop shortcuts. All subprocess and compositor I/O is off Qt.

Wayland input uses a private virtual keyboard or ydotoold only if uinput is already
accessible. No package install, privilege, shared daemon, shell or autostart.
"""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time
import uuid

from .. import paths


class DesktopTools:
    def __init__(self, *, env=None, run=subprocess.run, desktop_show=None):
        self.env = dict(os.environ if env is None else env)
        self.run = run
        self.desktop_show = desktop_show
        self.daemon = None
        self.directory = None
        self.socket = None
        self.socket_directory = None
        self.capture = None
        self.keyboard = None
        self.keyboard_stack = ExitStack()

    def _call(self, argv, timeout=5):
        result = self.run(argv, env=self.env, capture_output=True, timeout=timeout)
        if result.returncode:
            raise RuntimeError("O desktop não confirmou a solicitação; não houve repetição")
        return result.stdout.decode(errors="replace").strip()

    def _input(self):
        if self.env.get("XDG_SESSION_TYPE") != "wayland":
            binary = shutil.which("xdotool")
            if not binary or not self.env.get("DISPLAY"):
                raise RuntimeError("Entrada indisponível: requer X11/xdotool ou Wayland/uinput")
            return binary, False
        binary, daemon = shutil.which("ydotool"), shutil.which("ydotoold")
        if not os.access("/dev/uinput", os.W_OK):
            raise RuntimeError("Entrada indisponível sem acesso a /dev/uinput")
        if self.keyboard is not None or not (binary and daemon):
            if self.keyboard is None:
                from .deck_mapper import _virtual, _ready_outputs
                name = "Folego Onscreen Keyboard"
                with ExitStack() as stack:
                    output = _virtual(stack, name, range(1, 128))
                    if not _ready_outputs([output], (name,)):
                        raise RuntimeError("KWin não confirmou o teclado do Fôlego")
                    self.keyboard_stack = stack.pop_all()
                    self.keyboard = output
            return None, True
        if self.daemon is not None and self.daemon.poll() is not None:
            self.close()
            raise RuntimeError("A entrada encerrou; clique novamente para reconectar")
        if self.daemon is None:
            from ..safely.jobtemp import prepare_job_environment
            prepared = prepare_job_environment(self.env, root=paths.data_dir() / "desktop-input")
            self.directory = Path(prepared["TMPDIR"])
            # Unix socket addresses are limited to ~108 bytes. Keep only this
            # short IPC endpoint in XDG_RUNTIME_DIR; all payloads/TMPDIR stay on
            # persistent disk. Never use a shared daemon or a user's socket.
            runtime = Path(self.env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
            info = runtime.stat()
            if runtime.is_symlink() or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
                raise RuntimeError("Diretório de comunicação privado indisponível")
            self.socket_directory = Path(tempfile.mkdtemp(prefix="folego-input-", dir=runtime))
            self.socket = self.socket_directory / "input.sock"
            if len(os.fsencode(self.socket)) >= 104:
                raise RuntimeError("Caminho de comunicação excede o limite do sistema")
            self.env.update(TMPDIR=str(self.directory), YDOTOOL_SOCKET=str(self.socket))
            self.daemon = subprocess.Popen([daemon, "--socket-path", str(self.socket),
                                             "--socket-perm", "0600"], env=self.env,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            end = time.monotonic() + 4
            while time.monotonic() < end:
                if self.daemon.poll() is not None:
                    raise RuntimeError("Não foi possível preparar a entrada virtual")
                try:
                    if stat.S_ISSOCK(self.socket.stat().st_mode):
                        time.sleep(1)  # udev/compositor enumeration is asynchronous
                        return binary, True
                except FileNotFoundError:
                    pass
                time.sleep(.03)
            raise RuntimeError("Entrada não ficou pronta no prazo; solicitação não enviada")
        return binary, True

    def keys(self, codes):
        if (not codes or len(codes) > 8 or any(type(k) is not int or not 1 <= k <= 127 for k in codes)):
            raise ValueError("combinação inválida")
        # The first call can wait for enumeration. Do not deliver the first
        # key to a different window if the user switched during that wait.
        opening = (self.env.get("XDG_SESSION_TYPE") == "wayland" and self.keyboard is None
                   and self.daemon is None and shutil.which("kdotool") is not None)
        if opening:
            from .editable_text import foreground
            before = foreground(self.env)
        binary, wayland = self._input()
        if opening and foreground(self.env) != before:
            raise RuntimeError("O foco mudou. Toque no campo e tente novamente.")
        if wayland and binary is None:
            from .deck_mapper import _emit
            try:
                _emit([self.keyboard], [(1, key, 1) for key in codes])
                _emit([self.keyboard], [(1, key, 0) for key in reversed(codes)])
            except OSError:
                self.close()
                raise RuntimeError("Envio não confirmado. Confira o texto antes de continuar.") from None
        elif wayland:
            args = [f"{key}:1" for key in codes] + [f"{key}:0" for key in reversed(codes)]
            self._call([binary, "key", "--key-delay", "5", *args])
        else:
            symbols = {29: "ctrl", 42: "shift", 56: "alt", 125: "super", 15: "Tab", 57: "space",
                       14: "BackSpace", 28: "Return", 110: "Insert", 1: 'Escape', 111: 'Delete',
                       102: 'Home', 107: 'End', 105: 'Left', 106: 'Right', 103: 'Up', 108: 'Down',
                       104: 'Prior', 109: 'Next'}
            symbols.update({code: f'F{i}' for i, code in enumerate([*range(59, 69), 87, 88], 1)})
            for text, values in (("1234567890", range(2, 12)), ("qwertyuiop", range(16, 26)),
                                 ("asdfghjkl", range(30, 39)), ("zxcvbnm", range(44, 51))):
                symbols.update(zip(values, text))
            if any(code not in symbols for code in codes):
                raise ValueError("tecla não suportada no backend X11")
            self._call([binary, "key", "--delay", "5", "+".join(symbols[c] for c in codes)])
        return "Solicitação de tecla enviada ao aplicativo em foco"

    def perform(self, action, value=None):
        if action == 'show-desktop':
            return self.show_desktop()
        if action == 'standard-macro':
            from ..core.custom_prompts import standard_shortcut, shortcut_codes
            return self.keys(shortcut_codes(standard_shortcut(value)))
        if action in ('custom-load', 'custom-save', 'custom-use'):
            from ..core.custom_prompts import CustomPrompts, shortcut_codes
            store = CustomPrompts(env=self.env)
            if action == 'custom-load': return store.read()
            if action == 'custom-save': return store.save(value['entries'], value['revision'])
            entry = store.resolve(value['id'], value['revision'])
            if entry['kind'] == 'text': return dict(operation='custom-copy', text=entry['text'])
            if entry['action'] == 'keys': return self.keys(shortcut_codes(entry['shortcut']))
            return self.show_desktop()
        if action == 'keyboard-prepare':
            if self.env.get('XDG_SESSION_TYPE') == 'wayland':
                from .keyboard_focus import ensure
                return ensure(self.env, self.run, app_id=value or 'folego')
            return 'Teclado preparado'
        if action in ('select_all', 'delete_all'):
            from .editable_text import edit_focused
            return edit_focused(action, env=self.env, send_key=self.keys, prepare_input=self._input)
        if action == "copy":
            # Standard alternate editing keys: Ctrl+C in a terminal can signal
            # its foreground job. Copy must never turn into an interrupt.
            return self.keys([29, 110])
        if action == "paste":
            return self.keys([42, 110])
        if action == "key":
            return self.keys(value)
        if action == "print":
            if self.capture is not None and self.capture.poll() is None:
                return "A captura já está aberta; conclua ou cancele na ferramenta de captura"
            binary = shutil.which("spectacle")
            if not binary:
                raise RuntimeError("Captura indisponível: Spectacle não encontrado")
            # Hand off to its native interactive selection; no disk path or
            # capture is silently chosen. Never report an image was saved.
            self.capture = subprocess.Popen([binary, "--new-instance", "--region"], env=self.env,
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                             start_new_session=True)
            return "Selecione a região na ferramenta de captura"
        if action == 'capture-status':
            return dict(operation='capture-status', active=self.capture is not None and self.capture.poll() is None)
        if action == 'widget-geometry':
            return dict(operation='widget-geometry', geometry=self._own_widget_geometry())
        if action in ('capture-place', 'widget-place'):
            geometry = tuple(value)
            backend = self
            class OwnGeometry:
                def wait(self, seconds):
                    end = time.monotonic() + seconds
                    while time.monotonic() < end:
                        try:
                            actual = backend._own_widget_geometry()
                            if all(abs(observed - wanted) <= 1 for observed, wanted in zip(actual, geometry)):
                                return True
                        except (RuntimeError, ValueError):
                            pass
                        time.sleep(.04)
                    return False
            self.position('Fôlego — widget', geometry, confirmation=OwnGeometry())
            return dict(operation='widget-place', geometry=geometry) if action == 'widget-place' else ''
        if action == "position":
            return self.position(*value)
        raise ValueError("atalho desconhecido")

    def _own_widget_geometry(self):
        windows = self._call(['kdotool', 'search', '--all', '--pid', str(os.getpid()),
                              '--name', '^Fôlego — widget$']).splitlines()
        if len(windows) != 1:
            raise RuntimeError('Janela própria do widget não identificada de forma única')
        raw = self._call(['kdotool', 'getwindowgeometry', windows[0]])
        match = re.search(r'Position:\s*([-0-9.]+),([-0-9.]+)\s+Geometry:\s*([-0-9.]+)x([-0-9.]+)', raw)
        if match is None:
            raise RuntimeError('Geometria do widget não confirmada')
        geometry = tuple(round(float(value)) for value in match.groups())
        if geometry[2] <= 0 or geometry[3] <= 0:
            raise RuntimeError('Geometria do widget inválida')
        return geometry

    def show_desktop(self):
        binary = shutil.which('qdbus6')
        if not binary:
            raise RuntimeError('Mostrar área de trabalho requer KDE/KWin nesta integração')
        query = [binary, 'org.kde.KWin', '/KWin', 'org.kde.KWin.showingDesktop']
        before = self._call(query)
        if before == 'true': return 'A área de trabalho já está visível'
        if before != 'false': raise RuntimeError('Estado da área de trabalho não confirmado; solicitação não enviada')
        if self.desktop_show is None:
            raise RuntimeError('Conexão persistente com o desktop indisponível; solicitação não enviada')
        # KWin cancels showDesktop when the requesting D-Bus client exits.
        # The GUI supplies its persistent connection; a short-lived qdbus
        # process would immediately undo the effect.
        self.desktop_show()
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if self._call(query) == 'true': return 'Área de trabalho exibida'
            time.sleep(.05)
        raise RuntimeError('Pedido enviado; área de trabalho não confirmada. Não houve repetição')

    def position(self, caption, geometry, service=None, confirmation=None):
        """KWin can move only this process's uniquely titled keyboard or widget."""
        binary = shutil.which("qdbus6")
        if not binary:
            raise RuntimeError("Posicionamento Wayland não confirmado: qdbus6/KWin ausente")
        # This is a single IPC script, not a child job. Keep it private and
        # alive until KWin unloads it, without consuming retained job slots.
        from ..core.tmpfs import read_mounts_checked
        from ..safely.jobtemp import _validate_job_root, _check_job_root_owner
        root = paths.data_dir() / "kwin-ipc"
        mounts, problem = read_mounts_checked()
        if problem:
            raise RuntimeError("Não foi possível verificar o disco para o KWin")
        _validate_job_root(root, mounts)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        _check_job_root_owner(root)
        with tempfile.NamedTemporaryFile(dir=root, suffix=".js") as script:
            return self._position_script(binary, Path(script.name), caption, geometry, service, confirmation)

    def _position_script(self, binary, source, caption, geometry, service, confirmation):
        x, y, width, height = (int(n) for n in geometry)
        name = "folego-keyboard-" + uuid.uuid4().hex
        source.write_text("const matches = workspace.windowList().filter(w => w.pid === "
                          + str(os.getpid()) + " && w.caption === " + json.dumps(caption) + ");\n"
                          + "if (matches.length === 1) { const w = matches[0]; w.keepAbove = true;"
                          + ("function report(){ const g=w.frameGeometry; callDBus(" + json.dumps(service)
                             + ', "/keyboard", "org.folego.Keyboard", "placed", '
                             + json.dumps(caption) + ", JSON.stringify([g.x,g.y,g.width,g.height,!w.wantsInput])); }"
                             + "w.frameGeometryChanged.connect(report);" if service else "")
                          + f" w.frameGeometry = {{x:{x},y:{y},width:{width},height:{height}}}; "
                          + ("report();" if service else "")
                          + " }\n")
        script = self._call([binary, "org.kde.KWin", "/Scripting",
                             "org.kde.kwin.Scripting.loadScript", str(source), name])
        if not script.isdigit():
            raise RuntimeError("KWin não confirmou o script próprio")
        try:
            self._call([binary, "org.kde.KWin", "/Scripting/Script" + script,
                        "org.kde.kwin.Script.run"])
            if confirmation is None or not confirmation.wait(3):
                raise RuntimeError("O compositor não confirmou a posição da janela")
        finally:
            self._call([binary, "org.kde.KWin", "/Scripting",
                        "org.kde.kwin.Scripting.unloadScript", name])
        return ""

    def close(self):
        self.keyboard_stack.close()
        self.keyboard = None
        if self.daemon is not None:
            if self.daemon.poll() is None:
                self.daemon.terminate()  # only the Popen child this instance created
                try:
                    self.daemon.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    # No forced kill and no second daemon while ownership is live.
                    return False
            self.daemon = None
        if self.socket_directory is not None:
            # Only our endpoint, after the exact Popen child has been reaped.
            if self.socket is not None and self.socket.exists():
                self.socket.unlink()
            try:
                self.socket_directory.rmdir()
            except OSError:
                pass  # unexpected files are preserved
            self.socket_directory = None
        return True
