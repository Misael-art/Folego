"""Bounded audio queue shared by the AI monitor and the options preview."""
from collections import deque
from PySide6.QtCore import QObject, Signal

from ..core.ai_alerts import AlertTracker, TONES
from ..adapters.notification_audio import NotificationAudio
from .desktop_shortcuts import DesktopController
from .desktop_preferences import enabled, SOUNDS, RAISE_VOLUME


class AlertSounds(QObject):
    feedback = Signal(str)
    deliveries_observed = Signal(object)
    accounts_observed = Signal(object)

    def __init__(self, parent=None, *, controller=None):
        super().__init__(parent)
        self.tracker = AlertTracker()
        self._modes = {}
        self._quota_paused = False
        self.pending = deque()
        self.closed = False
        self.controller = controller or DesktopController(self, backend=NotificationAudio())
        self.controller.feedback.connect(self.feedback)
        self.controller.busy_changed.connect(self._busy)

    def start(self):
        if self.controller.future is None and not self.closed: self.controller.request('alert-recover')

    def configure_quotas(self, modes, *, paused=False):
        self._modes = dict(modes)
        self._quota_paused = paused
        # A queued quota cue must not outlive a mute, pause or account change.
        self.pending = deque(entry for entry in self.pending if not entry[2])

    def _quotas(self, rows):
        changes = self.tracker.quota_events(rows)
        others = (self.tracker.reset_changes(rows) + self.tracker.pace_changes(rows)
                  + self.tracker.limit_changes(rows))
        if self._quota_paused:
            return
        notices = []
        tones = {}
        for event in changes + others:
            kind = event['kind']
            key = event.get('metric', 'ai_' + event['provider'])
            if kind in ('available', 'expiring') and event['provider'] == 'codex' and 'ai_tickets' in self._modes:
                key = 'ai_tickets'
            mode = self._modes.get(key, 'legacy')
            if mode in ('show', 'alarm') or (mode == 'legacy' and kind in (
                    'available', 'expiring', 'pace', 'limit-over')):
                notices.append(event)
            if mode in ('legacy', 'alarm') and (key != 'ai_extra' or mode == 'alarm'):
                tone = {'pace': 'low', 'limit-over': 'reset', 'available': 'reset',
                        'model-open': 'restored', 'model-closed': 'empty',
                        'expiring': 'reset'}.get(kind, kind)
                tones[tone] = tones.get(tone, False) or mode == 'alarm'
        if notices:
            self.accounts_observed.emit(notices)
        if enabled(SOUNDS):
            for tone, tray in tones.items():
                self._enqueue(tone, quota=True, tray=tray)

    def observe(self, kind, rows):
        try:
            if kind == 'quotas':
                return self._quotas(rows)
            changes = self.tracker.delivery_changes(rows)
            if changes:
                self.deliveries_observed.emit(changes)
            if not enabled(SOUNDS): return
            for tone in changes: self._enqueue(tone)
        except (ValueError, RuntimeError) as exc: self.feedback.emit(str(exc))

    def preview(self, tone):
        if tone == 'indicator':
            self.indicator_alarm(preview=True)
        elif tone in TONES:
            self._enqueue(tone, preview=True)

    def indicator_alarm(self, *, preview=False):
        """Never raise volume, unmute or enqueue a resource alarm for later playback."""
        if self.closed:
            return
        try:
            if not preview and not enabled(SOUNDS):
                return
        except ValueError as exc:
            self.feedback.emit(str(exc))
            return
        if self.controller.future is not None:
            if preview:
                self.feedback.emit("Outro aviso está em andamento. O teste não entrou na fila.")
            return False
        self.controller.request("alert-play", {"tone": "indicator", "raise_volume": False})

    def battery_cue(self, tone):
        if tone in TONES and enabled(SOUNDS): self._enqueue(tone)

    def _enqueue(self, tone, preview=False, *, quota=False, tray=False):
        if self.closed or any(entry[0] == tone for entry in self.pending): return
        # At most one pending instance per known cue. Coincident accounts
        # coalesce while pending, without losing quota/completion identities.
        self.pending.append((tone, preview, quota, tray))
        self._next()

    def _next(self):
        if self.closed or self.controller.future is not None or not self.pending: return
        while self.pending:
            tone, preview, quota, tray = self.pending.popleft()
            try:
                if quota and self._quota_paused: continue
                if not preview and not enabled(SOUNDS): continue
                value = dict(tone=tone, raise_volume=False if tray else enabled(RAISE_VOLUME))
            except ValueError as exc: self.feedback.emit(str(exc)); return
            self.controller.request('alert-play', value)
            return

    def _busy(self, busy):
        if not busy: self._next()

    def shutdown(self):
        self.closed = True
        self.pending.clear()
        self.controller.close()
