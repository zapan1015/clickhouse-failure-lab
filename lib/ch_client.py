"""ClickHouse HTTP 인터페이스 경량 클라이언트 (표준 라이브러리 기반)."""

from __future__ import annotations

import csv
import io
import json
import urllib.parse
import urllib.request
from typing import Any


class ClickHouseClient:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8123,
        user: str = "default",
        password: str = "",
        timeout: int = 60,
    ) -> None:
        self.base_url = f"http://{host}:{port}/"
        self.user = user
        self.password = password
        self.timeout = timeout

    def execute(self, sql: str, params: dict[str, Any] | None = None) -> str:
        query_params = {"user": self.user}
        if self.password:
            query_params["password"] = self.password
        if params:
            query_params.update({k: str(v) for k, v in params.items()})
        url = f"{self.base_url}?{urllib.parse.urlencode(query_params)}"
        req = urllib.request.Request(url, data=sql.encode("utf-8"), method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return resp.read().decode("utf-8")

    def query_json(self, sql: str) -> list[dict[str, Any]]:
        raw = self.execute(f"{sql.rstrip(';')} FORMAT JSONEachRow")
        if not raw.strip():
            return []
        return [json.loads(line) for line in raw.strip().splitlines()]

    def query_csv(self, sql: str) -> tuple[list[str], list[list[str]]]:
        raw = self.execute(f"{sql.rstrip(';')} FORMAT CSVWithNames")
        reader = csv.reader(io.StringIO(raw))
        rows = list(reader)
        if not rows:
            return [], []
        return rows[0], rows[1:]

    def server_version(self) -> str:
        return self.execute("SELECT version()").strip()

    def ping(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}ping", timeout=3) as resp:
                return resp.read().decode("utf-8").strip() == "Ok."
        except Exception:
            return False
