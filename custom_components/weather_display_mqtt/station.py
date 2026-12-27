"""One MQTT subscription per station, shared by every platform."""

from __future__ import annotations

from collections.abc import Callable
import time

from homeassistant.components import mqtt
from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from . import parser
from .const import EXPIRE_AFTER

# Topics kept for diagnostics.
MAX_TOPICS = 200


class Station:
    """Receives a station's messages and passes them to the platforms."""

    def __init__(self, prefix: str) -> None:
        self.prefix = prefix
        self.messages: dict[str, dict[str, str]] = {}
        # Called with each topic and value, and every 30 seconds.
        self.listeners: list[Callable[[str, str], None]] = []
        self.tickers: list[Callable[[], None]] = []
        # Set by the sensor platform, for the button.
        self.remove_unused: Callable[[], None] | None = None
        self._since: float | None = None
        self._last: float | None = None

    @callback
    def received(self, msg: mqtt.ReceiveMessage) -> None:
        """Handle a message under the prefix."""
        topic = msg.topic[len(self.prefix) + 1 :]
        if topic in self.messages or len(self.messages) < MAX_TOPICS:
            self.messages[topic] = {
                "payload": msg.payload[:255],
                "received": dt_util.now().isoformat(timespec="seconds"),
            }
        text = parser.unwrap(msg.payload)
        if not topic or text is None:
            return
        now = time.monotonic()
        if self._last is None or now - self._last >= EXPIRE_AFTER:
            self._since = now
        self._last = now
        for listener in self.listeners:
            listener(topic, text)

    @callback
    def tick(self, _now=None) -> None:
        """Let the platforms expire stale values."""
        for ticker in self.tickers:
            ticker()

    def steady(self) -> bool:
        """Whether data has been arriving long enough to call a topic unused."""
        if self._since is None:
            return False
        now = time.monotonic()
        return now - self._last < EXPIRE_AFTER <= now - self._since
