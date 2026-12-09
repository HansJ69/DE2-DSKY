"""
dsky_keypad.py — Obsluha matice tlacitek 4x5 s debouncingem a FIFO frontou udalosti
(zjednoduseny model udalosti inspirovany pygame.event).
"""

import time
from machine import Pin
import hw_config as cfg


class EventType:
    """Typy udalosti klavesnice."""
    KEY_DOWN = 1
    KEY_UP = 2


class KeyEvent:
    """Jedna udalost stisku nebo uvolneni tlacitka."""

    def __init__(self, key, event_type, timestamp_ms):
        self.key = key
        self.event_type = event_type
        self.timestamp_ms = timestamp_ms

    def __repr__(self):
        label = "KEY_DOWN" if self.event_type == EventType.KEY_DOWN else "KEY_UP"
        return "KeyEvent(key={!r}, type={}, ts={})".format(self.key, label, self.timestamp_ms)


class KeypadMatrix:
    """Skenuje matici tlacitek 4x5, filtruje zakmity a uklada udalosti do fronty."""

    def __init__(
        self,
        row_pins=cfg.KEYPAD_ROW_PINS,
        col_pins=cfg.KEYPAD_COL_PINS,
        keymap=cfg.KEYPAD_MAP,
        debounce_ms=cfg.KEYPAD_DEBOUNCE_MS,
        max_events=cfg.KEYPAD_MAX_EVENTS,
        active_low=cfg.KEYPAD_ACTIVE_LOW,
    ):
        self._keymap = keymap
        self._debounce_ms = int(debounce_ms)
        self._max_events = int(max_events)
        self._active_low = bool(active_low)

        self._inactive_row_val = cfg.BIT_MASK_ONE if self._active_low else cfg.BYTE_ZERO
        self._active_row_val = cfg.BYTE_ZERO if self._active_low else cfg.BIT_MASK_ONE
        col_pull = Pin.PULL_UP if self._active_low else Pin.PULL_DOWN

        self._row_pins = [Pin(p, Pin.OUT, value=self._inactive_row_val) for p in row_pins]
        self._col_pins = [Pin(p, Pin.IN, col_pull) for p in col_pins]

        self._stable_state = {}
        self._last_raw_state = {}
        self._last_change_ms = {}
        self._event_queue = []

        now_ms = time.ticks_ms()
        for row in self._keymap:
            for key in row:
                if key is not None:
                    self._stable_state[key] = False
                    self._last_raw_state[key] = False
                    self._last_change_ms[key] = now_ms

    def _push_event(self, event):
        if len(self._event_queue) >= self._max_events:
            self._event_queue.pop(cfg.ZERO_VALUE)
        self._event_queue.append(event)

    def inject_event(self, key, event_type=EventType.KEY_DOWN, timestamp_ms=None):
        """Vlozi virtualni udalost tlacitka (napr. z webu) primo do FIFO fronty."""
        if timestamp_ms is None:
            timestamp_ms = time.ticks_ms()
        self._push_event(KeyEvent(key, event_type, timestamp_ms))

    def scan(self, now_ms=None):
        """Proskenuje vsechny radky/sloupce a vyhodnoti debounce."""
        if now_ms is None:
            now_ms = time.ticks_ms()

        for r_idx, row_pin in enumerate(self._row_pins):
            row_pin.value(self._active_row_val)
            time.sleep_us(cfg.KEYPAD_SETTLE_US)

            row_keys = self._keymap[r_idx]
            for c_idx, col_pin in enumerate(self._col_pins):
                key = row_keys[c_idx]
                if key is None:
                    continue

                raw_val = col_pin.value()
                is_pressed = (raw_val == self._active_row_val)

                if is_pressed != self._last_raw_state[key]:
                    self._last_raw_state[key] = is_pressed
                    self._last_change_ms[key] = now_ms
                elif is_pressed != self._stable_state[key]:
                    if time.ticks_diff(now_ms, self._last_change_ms[key]) >= self._debounce_ms:
                        self._stable_state[key] = is_pressed
                        ev_type = EventType.KEY_DOWN if is_pressed else EventType.KEY_UP
                        self._push_event(KeyEvent(key, ev_type, now_ms))

            row_pin.value(self._inactive_row_val)

    def get_events(self):
        """Vrati seznam vsech cekajicich udalosti (FIFO) a frontu vyprazdni."""
        events = self._event_queue
        self._event_queue = []
        return events

    def pop_event(self):
        """Vrati a odebere nejstarsi udalost z fronty, nebo None."""
        if not self._event_queue:
            return None
        return self._event_queue.pop(cfg.ZERO_VALUE)

    def has_events(self):
        """Vraci True, pokud ve fronte ceka alespon jedna udalost."""
        return len(self._event_queue) > cfg.ZERO_VALUE

    def clear_events(self):
        """Vyprazdni frontu udalosti."""
        self._event_queue = []

    def is_pressed(self, key):
        """Vrati aktualni potvrzeny stav konkretniho tlacitka."""
        return self._stable_state.get(key, False)
