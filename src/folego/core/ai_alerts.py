"""Confirmed AI transitions. Pure state, no Qt, input or audio effects."""
from . import ai_sessions
import time

TONES = ('codex', 'web', 'claude', 'grok', 'low', 'empty', 'restored', 'reset',
         'battery-75', 'battery-50', 'battery-25', 'battery-10')


class AlertTracker:
    def __init__(self, *, now=None):
        self.started_at = time.time() if now is None else now
        self.quotas = {}
        self.models = {}
        self.deliveries = {}
        self.resets = {}
        self.reset_warned = {}
        self.pace_warned = {}
        self.limits = {}

    def quota_changes(self, items, now=None):
        return list(dict.fromkeys(e['kind'] for e in self.quota_events(items, now)))

    def quota_events(self, items, now=None):
        """Compare each named window only to itself, even when another is tighter."""
        now = time.time() if now is None else now
        events = []
        for item in items:
            provider = item.get('provider')
            account = item.get('account_id')
            if provider not in ai_sessions.NAMES or not account:
                continue
            for model in item.get('models', ()):
                available = ai_sessions.model_state(item, model, now)
                if available is None:
                    continue
                key = (provider, account, model['name'])
                seen = item['observed_at']
                last, previous = self.models.get(key, (0, None))
                if seen <= last or (not last and len(self.models) >= 1536):
                    continue
                self.models[key] = seen, available
                if previous is not None and available != previous:
                    events.append(dict(kind='model-open' if available else 'model-closed',
                                       provider=provider, metric='ai_extra', window=model['name'],
                                       label=item.get('label') or ai_sessions.NAMES[provider],
                                       at=model.get('available_at')))
            windows = [] if item.get('partial') or item.get('blocked') else item.get('windows', ())
            for group, rows in (('ai_' + provider, windows), ('ai_extra', item.get('scoped_windows', ()))):
                for window in rows:
                    left = ai_sessions.window_remaining(item, window, now)
                    if left is None:
                        continue
                    name = window['name']
                    key = (provider, account, group, window.get('feature'), name)
                    at = window.get('observed_at', item['observed_at'])
                    reset = window['resets_at']
                    previous = self.quotas.get(key)
                    if previous and at <= previous[0]:
                        continue
                    if previous is None and len(self.quotas) >= 2048:
                        continue
                    self.quotas[key] = at, left, reset
                    if previous is None:
                        continue
                    _, old, old_reset = previous
                    if left == 0 and old > 0:
                        kind = 'empty'
                    elif 0 < left <= 20 < old:
                        kind = 'low'
                    elif left > old and (old == 0 or old <= 20 < left or reset > old_reset or left - old >= 20):
                        kind = 'restored'
                    else:
                        continue
                    events.append(dict(provider=provider, kind=kind, metric=group, window=name,
                                       label=item.get('label') or ai_sessions.NAMES[provider],
                                       remaining=left, at=reset))
        return events

    def reset_changes(self, items, now=None):
        """New redeemable resets and a single last-day reminder per expiry.

        An unknown count keeps the previous reference; it is never read as zero.
        """
        now = time.time() if now is None else now
        events = []
        for item in items:
            provider, account = item.get('provider'), item.get('account_id')
            if provider not in ai_sessions.NAMES or not account: continue
            count = ai_sessions.available_resets(item, now)
            if count is None: continue
            credits = item['reset_credits']
            key = (provider, account, bool(credits.get('declared')))
            seen = ai_sessions.timestamp(credits['observed_at'])
            last, previous = self.resets.get(key, (0, None))
            if seen < last or (seen == last and count != previous):
                continue
            self.resets[key] = seen, count
            expiry = ai_sessions.timestamp(credits.get('expires_at'))
            event = dict(provider=provider, label=item.get('label') or ai_sessions.NAMES[provider],
                         count=count, expires_at=expiry, declared=key[2])
            if previous is not None and count > previous:  # startup is a silent baseline
                events.append(dict(event, kind='available'))
                if expiry and expiry - now <= 86400: self.reset_warned[key] = expiry
            elif count and expiry and expiry - now <= 86400 and self.reset_warned.get(key) != expiry:
                self.reset_warned[key] = expiry
                events.append(dict(event, kind='expiring'))
        return events

    def pace_changes(self, items, now=None):
        """One notice per long window whose local estimate ends before its reset."""
        now = time.time() if now is None else now
        events = []
        for item in items:
            provider, account = item.get('provider'), item.get('account_id')
            if provider not in ai_sessions.NAMES or not account: continue
            for pace in ai_sessions.pace_forecast(item, now):
                key = (provider, account, pace['name'])
                if pace['duration_minutes'] < 1440 or self.pace_warned.get(key) == pace['resets_at']: continue
                self.pace_warned[key] = pace['resets_at']
                events.append(dict(kind='pace', provider=provider, window=pace['name'], at=pace['at'],
                                   label=item.get('label') or ai_sessions.NAMES[provider]))
        return events

    def limit_changes(self, items, now=None):
        """A declared Web limit date that passes while observed; never at startup."""
        now = time.time() if now is None else now
        events = []
        for item in items:
            provider, account, until = item.get('provider'), item.get('account_id'), item.get('declared_limit_until')
            if provider not in ai_sessions.NAMES or not account: continue
            key = (provider, account)
            if not until:
                self.limits.pop(key, None)
            elif until > now:
                self.limits[key] = until
            elif self.limits.pop(key, None) == until:
                events.append(dict(kind='limit-over', provider=provider, at=until,
                                   label=item.get('label') or ai_sessions.NAMES[provider]))
        return events

    def delivery_changes(self, rows, now=None):
        now = time.time() if now is None else now
        deliveries = {}
        for row in rows:
            provider = row.get('provider')
            if provider not in ai_sessions.NAMES or row.get('count') is None: continue
            pending = {p['event']: p for p in row.get('pending', []) if isinstance(p.get('event'), str)}
            seen = self.deliveries.setdefault(provider, set())
            # Acknowledgment, partial reads and new requests must not replay old
            # completion sounds. Overflow protects instead of silently evicting.
            if len(seen) + len(pending.keys() - seen) > 16384:
                raise ValueError('Histórico sonoro excede o limite; reinicie para estabelecer uma nova referência')
            count = sum(1 for event, receipt in pending.items()
                        if event not in seen and not any(receipt.get(flag) for flag in (
                            'delivery_failed', 'reported_web_mcp_error', 'web_capacity_error'))
                        and (at := ai_sessions.timestamp(receipt.get('at'))) is not None
                        and self.started_at <= at <= now)
            if count:
                deliveries[provider] = deliveries.get(provider, 0) + count
            seen.update(pending)
        return deliveries
