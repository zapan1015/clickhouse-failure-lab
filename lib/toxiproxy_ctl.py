"""Toxiproxy REST API 제어 유틸리티 (K1/K2 네트워크 지연·단절 주입용)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class ToxiproxyHTTPError(RuntimeError):
    """Toxiproxy REST API 오류 (응답 코드 및 본문 포함)."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"Toxiproxy HTTP {status_code}: {message}")


class ToxiproxyController:
    def __init__(self, host: str = "127.0.0.1", port: int = 8474) -> None:
        self.base_url = f"http://{host}:{port}"

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        body = ""
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace").strip()
            raise ToxiproxyHTTPError(e.code, error_body) from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Toxiproxy connection failed: {e.reason}") from e
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON response: {body}") from e

    def set_enabled(self, proxy_name: str, enabled: bool) -> Any:
        return self._request("POST", f"/proxies/{proxy_name}", {"enabled": enabled})

    def add_latency(self, proxy_name: str, latency_ms: int, jitter_ms: int = 0, name: str = "latency_down") -> Any:
        return self._request(
            "POST",
            f"/proxies/{proxy_name}/toxics",
            {
                "name": name,
                "type": "latency",
                "stream": "downstream",
                "toxicity": 1.0,
                "attributes": {"latency": latency_ms, "jitter": jitter_ms},
            },
        )

    def remove_toxic(self, proxy_name: str, toxic_name: str) -> None:
        self._request("DELETE", f"/proxies/{proxy_name}/toxics/{toxic_name}")

    def reset_all(self) -> Any:
        return self._request("POST", "/reset")
