"""
Centralised collection of parameterised SQL query strings.

All queries use '?' placeholders (pyodbc/DB-API 2 style) so that values
are passed separately — no f-string interpolation of user-controlled data.

Usage example
-------------
import pandas as pd
from quant_portfolio_analytics.db.connection import get_connection
from quant_portfolio_analytics.db import sql_templates as sql

conn = get_connection("SQLSRV")
df   = pd.read_sql(sql.DATE_RANGE_MONTHLY, conn, params=["2020-01-01", "2024-12-31"])
"""

# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------

DATE_RANGE_MONTHLY: str = """
    SELECT
        RIGHT(CAST(YEAR(Date) AS VARCHAR), 4) + '-' + FORMAT(Date, 'MM-dd') AS Date
    FROM upa.dbo.Desc_Dates
    WHERE Date BETWEEN ? AND ?
      AND MonthEnd = 1
    ORDER BY Date
"""

DATE_RANGE_BY_FREQ: str = """
    SELECT
        RIGHT(CAST(YEAR(Date) AS VARCHAR), 4) + '-' + FORMAT(Date, 'MM-dd') AS Date
    FROM upa.dbo.Desc_Dates
    WHERE Date BETWEEN ? AND ?
      AND {freq_filter}
    ORDER BY Date
"""

_FREQ_FILTER_MAP: dict[str, str] = {
    "D": "1=1",
    "M": "MonthEnd = 1",
    "Q": "QuarterEnd = 1",
    "Y": "YearEnd = 1",
}


def date_range_sql(frequency: str = "M") -> str:
    """Return the DATE_RANGE_BY_FREQ query with the correct frequency filter."""
    freq_filter = _FREQ_FILTER_MAP.get(frequency.upper())
    if freq_filter is None:
        raise ValueError(
            f"Invalid frequency '{frequency}'. Choose from: {list(_FREQ_FILTER_MAP)}"
        )
    return DATE_RANGE_BY_FREQ.format(freq_filter=freq_filter)


# ---------------------------------------------------------------------------
# Model history (maps date ranges → ModelInputId)
# ---------------------------------------------------------------------------

MODEL_HISTORY: str = """
    SELECT ModelInputId, ModelInputName, FromDate, ToDate
    FROM dbo.ModelHist
    ORDER BY FromDate
"""

# ---------------------------------------------------------------------------
# Fund / portfolio metadata
# ---------------------------------------------------------------------------

FUND_BY_ID: str = """
    SELECT PortfolioId, FundId, ShortName, Name
    FROM upa.dbo.Fund
    WHERE FundId = ?
"""

FUND_BENCHMARK: str = """
    SELECT BenchmarkId
    FROM upa.dbo.FundBenchmark
    WHERE FundId = ?
      AND InDate  <= ?
      AND OutDate >  ?
"""

SECTOR_NAMES: str = """
    SELECT AssetId, sectorname2
    FROM upa.dbo.Asset_V
    WHERE AssetClassCode = 'common'
"""

# ---------------------------------------------------------------------------
# Holdings
# ---------------------------------------------------------------------------

PORTFOLIO_HOLDINGS: str = """
    SELECT
        RIGHT(CAST(YEAR(Time_Stamp) AS VARCHAR), 4) + '-' + FORMAT(Time_Stamp, 'MM-dd') AS Time_Stamp,
        AssetId,
        Weight
    FROM eq.dbo.fnGetPortfolioHoldings(?, NULL, ?, ?, ?, ?)
"""
# params: fund_id, portfolio_id, date_str, currency, 1

BENCHMARK_HOLDINGS: str = """
    SELECT
        RIGHT(CAST(YEAR(Time_Stamp) AS VARCHAR), 4) + '-' + FORMAT(Time_Stamp, 'MM-dd') AS Time_Stamp,
        AssetId,
        Weight
    FROM eq.dbo.fnGetPortfolioHoldings(NULL, ?, NULL, ?, ?, ?)
"""
# params: benchmark_id, date_str, currency, 1

# ---------------------------------------------------------------------------
# Sector / Country / Size exposure (portfolio + benchmark weights over time)
# ---------------------------------------------------------------------------

EXPOSURE_WEIGHTS: str = """
    SELECT d.Date, a.AssetId, a.{groupby_col},
           h.w_pf, h.w_bm, h.w_act
    FROM upa.dbo.FundHoldings h
    JOIN upa.dbo.Desc_Dates   d ON d.Date = h.Date
    JOIN upa.dbo.Asset_V      a ON a.AssetId = h.AssetId
    WHERE h.FundId BETWEEN ? AND ?   -- placeholder: use (fund_id, fund_id)
      AND h.Date  BETWEEN ? AND ?
      AND d.{freq_col} = 1
      AND h.CurrencyCode = ?
    ORDER BY d.Date, a.{groupby_col}
"""

# ---------------------------------------------------------------------------
# MQA stored-procedure calls (executed via mqa_conn.connection.select)
# Note: these are template *strings* only; values are still injected before
# passing to the MQA helper which does not support '?' binding.
# Keep all inputs validated before use (see analytics/factor_exposure.py).
# ---------------------------------------------------------------------------

SP_FACTOR_EXPOSURE_ALPHA_GROUP: str = """
    EXEC upa.dbo.spFdFactorExposure
        @DateFrom        = '{date_from}',
        @DateTo          = '{date_to}',
        @Freq_S          = 'M',
        @FundId          = {fund_id},
        @ModelInputId    = {model_input_id},
        @GroupId_L       = {group_id},
        @DoStdStats_B    = 2,
        @DoFactSectAdj_B = 1,
        @DoSubstCompAsset = 1,
        @BaseCurrency    = 'EUR'
"""

SP_FACTOR_EXPOSURE_FACTOR: str = """
    EXEC upa.dbo.spFdFactorExposure
        @DateFrom        = '{date_from}',
        @DateTo          = '{date_to}',
        @Freq_S          = 'M',
        @FundId          = {fund_id},
        @FactorId_L      = {factor_id},
        @DoStdStats_B    = 2,
        @DoFactSectAdj_B = 1,
        @DoSubstCompAsset = 1,
        @BaseCurrency    = 'EUR'
"""
