import yfinance as yf
import pandas as pd
from typing import Dict, Any, Optional


def get_financial_metrics(ticker: str) -> dict:
    """
    Fetches financial data using yfinance.
    Acts as a fallback/alternative to SEC API for the Gatherer.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        
        # Safe extraction helper
        def get(key): return info.get(key, "N/A")

        # Extract last 5 years (or available) if possible, but for simplicity here strictly following the prompt's needed fields
        # The prompt asks for: Revenue, Net Income, OCF, Capex, Total Debt, Cash
        
        data = {
            "price": get("currentPrice"),
            "market_cap": get("marketCap"),
            "currency": get("currency"),
            "revenue": get("totalRevenue"),
            "net_income": get("netIncomeToCommon"),
            "debt_to_equity": get("debtToEquity"),
            "free_cash_flow": get("freeCashflow"),
            "operating_margins": get("operatingMargins"),
            "gross_margins": get("grossMargins"),
            "return_on_assets": get("returnOnAssets"),
            "return_on_equity": get("returnOnEquity"),
            "insider_ownership": get("heldPercentInsiders"),
            "institutional_ownership": get("heldPercentInstitutions"),
            "beta": get("beta"),
            # raw info for deeper analysis if needed
            "summary": get("longBusinessSummary"),
            "sector": get("sector"),
            "industry": get("industry")
        }
        return data
    except Exception as e:
        return {"error": f"Failed to fetch data for {ticker}: {str(e)}"}


def get_income_statement(ticker: str, years: int = 5) -> Dict[str, Any]:
    """
    Fetches annual income statement data for the specified number of years.
    
    Args:
        ticker: Stock ticker symbol
        years: Number of years of data to fetch (default 5)
    
    Returns:
        Dict with key metrics as lists (most recent first)
    """
    try:
        stock = yf.Ticker(ticker)
        income_stmt = stock.income_stmt
        
        if income_stmt is None or income_stmt.empty:
            return {"error": "No income statement data available"}
        
        # Limit to requested years
        income_stmt = income_stmt.iloc[:, :years]
        
        # Extract key rows, converting to lists for JSON serialization
        result = {}
        key_rows = [
            "Total Revenue", "Gross Profit", "Operating Income", "EBIT", "EBITDA",
            "Net Income", "Basic EPS", "Diluted EPS", "Research And Development"
        ]
        
        for row in key_rows:
            if row in income_stmt.index:
                values = income_stmt.loc[row].tolist()
                result[row] = [v if pd.notna(v) else None for v in values]
        
        # Add column dates for reference
        result["_dates"] = [str(col.date()) for col in income_stmt.columns]
        
        return result
    except Exception as e:
        return {"error": f"Failed to fetch income statement for {ticker}: {str(e)}"}


def get_balance_sheet(ticker: str, years: int = 5) -> Dict[str, Any]:
    """
    Fetches annual balance sheet data for the specified number of years.
    
    Args:
        ticker: Stock ticker symbol
        years: Number of years of data to fetch (default 5)
    
    Returns:
        Dict with key metrics as lists (most recent first)
    """
    try:
        stock = yf.Ticker(ticker)
        balance = stock.balance_sheet
        
        if balance is None or balance.empty:
            return {"error": "No balance sheet data available"}
        
        # Limit to requested years
        balance = balance.iloc[:, :years]
        
        # Extract key rows
        result = {}
        key_rows = [
            "Total Assets", "Total Liabilities Net Minority Interest",
            "Total Equity Gross Minority Interest", "Cash And Cash Equivalents",
            "Total Debt", "Net Debt", "Working Capital", "Retained Earnings",
            "Stockholders Equity", "Common Stock Equity"
        ]
        
        for row in key_rows:
            if row in balance.index:
                values = balance.loc[row].tolist()
                result[row] = [v if pd.notna(v) else None for v in values]
        
        # Add column dates for reference
        result["_dates"] = [str(col.date()) for col in balance.columns]
        
        return result
    except Exception as e:
        return {"error": f"Failed to fetch balance sheet for {ticker}: {str(e)}"}


def get_cash_flow_statement(ticker: str, years: int = 5) -> Dict[str, Any]:
    """
    Fetches annual cash flow statement data for the specified number of years.
    
    Args:
        ticker: Stock ticker symbol
        years: Number of years of data to fetch (default 5)
    
    Returns:
        Dict with key metrics as lists (most recent first)
    """
    try:
        stock = yf.Ticker(ticker)
        cashflow = stock.cashflow
        
        if cashflow is None or cashflow.empty:
            return {"error": "No cash flow data available"}
        
        # Limit to requested years
        cashflow = cashflow.iloc[:, :years]
        
        # Extract key rows
        result = {}
        key_rows = [
            "Operating Cash Flow", "Free Cash Flow", "Capital Expenditure",
            "Investing Cash Flow", "Financing Cash Flow",
            "Stock Based Compensation", "Depreciation And Amortization",
            "Repurchase Of Capital Stock", "Common Stock Dividend Paid"
        ]
        
        for row in key_rows:
            if row in cashflow.index:
                values = cashflow.loc[row].tolist()
                result[row] = [v if pd.notna(v) else None for v in values]
        
        # Add column dates for reference
        result["_dates"] = [str(col.date()) for col in cashflow.columns]
        
        return result
    except Exception as e:
        return {"error": f"Failed to fetch cash flow for {ticker}: {str(e)}"}


def get_comprehensive_financials(ticker: str, years: int = 5) -> Dict[str, Any]:
    """
    Fetches all financial data: info, income statement, balance sheet, and cash flow.
    This is the master function for data gathering.
    
    Args:
        ticker: Stock ticker symbol
        years: Number of years of historical data
    
    Returns:
        Dict with all financial data organized by statement type
    """
    result = {
        "ticker": ticker,
        "info": get_financial_metrics(ticker),
        "income_statement": get_income_statement(ticker, years),
        "balance_sheet": get_balance_sheet(ticker, years),
        "cash_flow": get_cash_flow_statement(ticker, years),
        "errors": []
    }
    
    # Collect any errors
    for key in ["info", "income_statement", "balance_sheet", "cash_flow"]:
        if isinstance(result[key], dict) and "error" in result[key]:
            result["errors"].append(f"{key}: {result[key]['error']}")
    
    return result


# Context-aware tool for Agent A (Gatherer)
def fetch_10k_text(ticker: str) -> str:
    """
    Simulated SEC 10-K Fetcher. 
    In the real implementation, this would use sec-api. 
    Here we return a placeholder or use yfinance descriptions to simulate reading.
    """
    # For now, we return financial summaries from yfinance as "text" source
    data = get_financial_metrics(ticker)
    return str(data)

