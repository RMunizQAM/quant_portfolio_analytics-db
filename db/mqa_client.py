"""
Thin singleton wrapper around qamio.MQAQueries.

Usage
-----
from quant_portfolio_analytics.db.mqa_client import get_mqa

mqa = get_mqa()
df  = mqa.connection.select("SELECT TOP 5 * FROM dbo.ModelHist")
"""
from __future__ import annotations

from qamio.backend.qamsql.mqa import MQAQueries

_instance: MQAQueries | None = None


def get_mqa() -> MQAQueries:
    """Return the shared MQAQueries singleton."""
    global _instance
    if _instance is None:
        _instance = MQAQueries()
    return _instance
