"""
Database connection factory.

Replaces the copy-pasted connect() function found in 10+ notebooks.
Uses functools.lru_cache so each (server, database) pair is connected once
per interpreter session.
"""
from __future__ import annotations

import pyodbc

VALID_SERVERS: frozenset[str] = frozenset({"SQLSRV", "MARKET-QA"})
_connections: dict[tuple[str, str], pyodbc.Connection] = {}


def get_connection(server: str, database: str = "upa") -> pyodbc.Connection:
    """Return a cached pyodbc connection for *server*/*database*.

    Args:
        server:   SQL Server hostname. Must be one of VALID_SERVERS.
        database: Target database. Defaults to 'upa'.

    Raises:
        ValueError: if *server* is not in VALID_SERVERS.
        pyodbc.Error: if the underlying connection fails.
    """
    if server not in VALID_SERVERS:
        raise ValueError(
            f"Invalid server '{server}'. Allowed values: {sorted(VALID_SERVERS)}"
        )

    key = (server, database)
    conn = _connections.get(key)

    # Re-open if closed or not yet created
    if conn is None or _is_closed(conn):
        conn = pyodbc.connect(
            f"Driver=SQL Server;"
            f"Server={server};"
            f"Database={database};"
            f"Trusted_Connection=yes;",
            autocommit=True,
        )
        _connections[key] = conn

    return conn


def close_all() -> None:
    """Close all cached connections (e.g. at end of script)."""
    for conn in _connections.values():
        try:
            conn.close()
        except Exception:
            pass
    _connections.clear()


def _is_closed(conn: pyodbc.Connection) -> bool:
    try:
        conn.cursor()
        return False
    except Exception:
        return True
