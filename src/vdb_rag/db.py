"""Connection helpers: parse a ``mariadb://`` DSN and open a PyMySQL connection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

import pymysql
from pymysql.connections import Connection

_TRUE = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class DSN:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    database: str
    ssl_ca: str | None = None
    ssl_verify: bool = True
    connect_timeout: int = 10

    @classmethod
    def parse(cls, dsn: str) -> DSN:
        """Parse ``mariadb://user:pass@host:3306/db?ssl_ca=/path/ca.pem&ssl_verify=true``."""
        parts = urlsplit(dsn)
        if parts.scheme not in {"mariadb", "mysql"}:
            raise ValueError("DSN must start with mariadb:// or mysql://")
        if not parts.hostname or not parts.path.strip("/"):
            raise ValueError("DSN needs a host and a database name")
        query = {k: v[-1] for k, v in parse_qs(parts.query).items()}
        return cls(
            host=parts.hostname,
            port=parts.port or 3306,
            user=unquote(parts.username or ""),
            password=unquote(parts.password or ""),
            database=parts.path.strip("/"),
            ssl_ca=query.get("ssl_ca"),
            ssl_verify=query.get("ssl_verify", "true").lower() in _TRUE,
            connect_timeout=int(query.get("connect_timeout", "10")),
        )

    def connect_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
            "charset": "utf8mb4",
            "connect_timeout": self.connect_timeout,
            "autocommit": False,
        }
        if self.ssl_ca:
            # vDB MariaDB: download the CA from the customer portal and verify the server.
            kwargs["ssl"] = {"ca": self.ssl_ca}
            kwargs["ssl_verify_cert"] = self.ssl_verify
            kwargs["ssl_verify_identity"] = self.ssl_verify
        return kwargs


def connect(dsn: str) -> Connection[Any]:
    return pymysql.connect(**DSN.parse(dsn).connect_kwargs())
