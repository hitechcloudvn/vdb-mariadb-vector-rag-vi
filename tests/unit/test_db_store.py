import pytest

from vdb_rag.db import DSN
from vdb_rag.store import parse_version, vector_literal


def test_dsn_parse_with_tls() -> None:
    dsn = DSN.parse("mariadb://app%40x:p%3Ass@db.example:3307/rag?ssl_ca=/etc/ca.pem")
    assert (dsn.host, dsn.port, dsn.user, dsn.password, dsn.database) == (
        "db.example",
        3307,
        "app@x",
        "p:ss",
        "rag",
    )
    kwargs = dsn.connect_kwargs()
    assert kwargs["ssl"] == {"ca": "/etc/ca.pem"}
    assert kwargs["ssl_verify_cert"] is True
    assert "p:ss" not in repr(dsn)


def test_dsn_without_tls_has_no_ssl() -> None:
    assert "ssl" not in DSN.parse("mysql://u@h/db").connect_kwargs()


@pytest.mark.parametrize("bad", ["postgres://u@h/db", "mariadb://u@h", "mariadb:///db"])
def test_dsn_rejects_bad_values(bad: str) -> None:
    with pytest.raises(ValueError):
        DSN.parse(bad)


def test_parse_version() -> None:
    assert parse_version("11.8.5-MariaDB-ubu2404") == (11, 8)
    with pytest.raises(ValueError):
        parse_version("unknown")


def test_vector_literal() -> None:
    assert vector_literal([0.1, 1, -0.123456789]) == "[0.1,1.0,-0.1234568]"
