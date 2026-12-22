"""Low-level RFC 6455 WebSocket and HTTP helpers for raw Chrome DevTools Protocol (Refs: ISSUE-107)."""

from __future__ import annotations

import base64
import json
import logging
import os
import socket
import struct
import threading
import urllib.parse
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)


def _encode_ws_frame(payload: str) -> bytes:
    """Encode a UTF-8 text WebSocket client frame (FIN + masked).

    Args:
        payload: JSON-RPC message string to send.

    Returns:
        RFC 6455 masked client WebSocket frame bytes.
    """
    data = payload.encode("utf-8")
    mask = os.urandom(4)
    header = bytearray([0x81])
    length = len(data)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.extend([0x80 | 126, (length >> 8) & 0xFF, length & 0xFF])
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", length))
    header.extend(mask)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return bytes(header) + masked


class CdpWebSocketTransport:
    """Minimal synchronous RFC 6455 WebSocket client for Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 30.0) -> None:
        """Open a WebSocket connection to a Chrome CDP target URL.

        Args:
            ws_url: WebSocket debugger URL (`ws://127.0.0.1:<port>/devtools/...`).
            timeout: Socket read/connect timeout in seconds.
        """
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)
        self._lock = threading.Lock()
        self._next_id = 0
        self._closed = False
        self._handshake(f"{host}:{port}", path)

    def _handshake(self, host_header: str, path: str) -> None:
        """Perform HTTP/1.1 WebSocket upgrade handshake with Chrome.

        Args:
            host_header: HTTP `Host` header value (`host:port`).
            path: WebSocket request path including query string.
        """
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket handshake closed prematurely")
            buf += chunk
        status_line = buf.split(b"\r\n", 1)[0]
        if b"101" not in status_line:
            raise ConnectionError(f"CDP WebSocket upgrade failed: {status_line!r}")

    def _read_exact(self, n: int) -> bytes:
        """Read exactly `n` bytes from the underlying socket.

        Args:
            n: Exact byte count to read.

        Returns:
            Bytes read from socket.
        """
        out = bytearray()
        while len(out) < n:
            chunk = self._sock.recv(n - len(out))
            if not chunk:
                raise ConnectionError("CDP WebSocket connection closed")
            out.extend(chunk)
        return bytes(out)

    def _read_frame(self) -> tuple[int, bytes]:
        """Read one WebSocket frame `(opcode, payload)`.

        Returns:
            Tuple of WebSocket opcode and unmasked payload bytes.
        """
        b1, b2 = self._read_exact(2)
        opcode = b1 & 0x0F
        masked = bool(b2 & 0x80)
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._read_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._read_exact(8))[0]
        mask = self._read_exact(4) if masked else b""
        payload = self._read_exact(length)
        if masked:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return opcode, payload

    def _read_message(self) -> dict[str, Any]:
        """Read a complete JSON message, handling fragmented frames and pings.

        Returns:
            Decoded JSON-RPC message dictionary.
        """
        fragments: list[bytes] = []
        while True:
            opcode, payload = self._read_frame()
            if opcode == 0x8:
                raise ConnectionError("CDP WebSocket closed by Chrome")
            if opcode == 0x9:
                self._sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))
                continue
            if opcode == 0xA:
                continue
            fragments.append(payload)
            if opcode in (0x1, 0x2) or len(fragments) > 1:
                try:
                    return dict(json.loads(b"".join(fragments).decode("utf-8")))
                except json.JSONDecodeError:
                    continue

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a CDP command and wait for its matching response.

        Args:
            method: CDP protocol method name (e.g., `Runtime.evaluate`).
            params: Optional CDP command parameters.

        Returns:
            CDP `result` dictionary.

        Raises:
            RuntimeError: When Chrome returns a CDP protocol error.
        """
        with self._lock:
            if self._closed:
                raise ConnectionError("CDP transport is closed")
            self._next_id += 1
            cmd_id = self._next_id
            msg = json.dumps({"id": cmd_id, "method": method, "params": params or {}})
            self._sock.sendall(_encode_ws_frame(msg))
            while True:
                resp = self._read_message()
                if resp.get("id") != cmd_id:
                    continue
                if "error" in resp:
                    raise RuntimeError(f"CDP error for {method}: {resp['error']}")
                return dict(resp.get("result") or {})

    def close(self) -> None:
        """Close the WebSocket socket cleanly."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            try:
                self._sock.close()
            except OSError:
                pass


def _http_json(url: str, method: str = "GET") -> Any:
    """Perform a short local HTTP request against Chrome's debugging endpoint.

    Args:
        url: Local `http://127.0.0.1:<port>/json...` endpoint URL.
        method: HTTP verb (`GET` or `PUT`).

    Returns:
        Parsed JSON response object.
    """
    req = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310 - local 127.0.0.1 CDP endpoint
        body = resp.read().decode("utf-8")
        return json.loads(body) if body.strip() else {}


def _open_new_tab(port: int) -> dict[str, Any]:
    """Open a fresh `about:blank` tab on the running Chrome debugging port.

    Args:
        port: Local Chrome debugging port.

    Returns:
        Target descriptor dict with `id` and `webSocketDebuggerUrl`.
    """
    url = f"http://127.0.0.1:{port}/json/new?about:blank"
    try:
        return dict(_http_json(url, method="PUT"))
    except Exception:
        return dict(_http_json(url, method="GET"))


def _close_tab(port: int, target_id: str) -> None:
    """Close a Chrome tab by target ID via HTTP `/json/close/<id>`.

    Args:
        port: Local Chrome debugging port.
        target_id: Chrome tab target ID.
    """
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/json/close/{target_id}")
        with urllib.request.urlopen(req, timeout=3):  # noqa: S310 - local 127.0.0.1 CDP endpoint
            pass
    except Exception as exc:
        logger.debug("Failed to close CDP tab %s: %s", target_id, exc)
