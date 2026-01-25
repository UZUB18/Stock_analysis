"""
Financial Metrics Calculator Module
===================================
Deterministic Python computations for financial analysis.
These metrics are computed programmatically to ensure accuracy,
rather than relying on LLM to perform the calculations.
"""

from typing import Dict, Any, Optional
import math


def calculate_rule_of_40(revenue_growth_pct: float, ebitda_margin_pct: float) -> float:
    """
    Rule of 40 = Revenue Growth % + EBITDA Margin %
    Used for SaaS/Cloud companies. Score >= 40 is considered healthy.
    
    Args:
        revenue_growth_pct: YoY revenue growth as percentage (e.g., 25 for 25%)
        ebitda_margin_pct: EBITDA margin as percentage (e.g., 15 for 15%)
    
    Returns:
        Rule of 40 score
    """
    if revenue_growth_pct is None or ebitda_margin_pct is None:
        return None
    return revenue_growth_pct + ebitda_margin_pct


def calculate_roic(nopat: float, invested_capital: float) -> float:
    """
    Return on Invested Capital = NOPAT / Invested Capital
    NOPAT = Net Operating Profit After Tax = EBIT * (1 - Tax Rate)
    Invested Capital = Total Equity + Total Debt - Cash
    
    Args:
        nopat: Net Operating Profit After Tax
        invested_capital: Total capital invested in the business
    
    Returns:
        ROIC as a decimal (0.15 = 15%)
    """
    if invested_capital is None or invested_capital == 0:
        return None
    if nopat is None:
        return None
    return nopat / invested_capital


def calculate_altman_z(
    working_capital: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    sales: float,
    total_assets: float,
    total_liabilities: float
) -> Dict[str, Any]:
    """
    Altman Z-Score - Bankruptcy Predictor
    Z = 1.2*A + 1.4*B + 3.3*C + 0.6*D + 1.0*E
    
    Where:
        A = Working Capital / Total Assets
        B = Retained Earnings / Total Assets
        C = EBIT / Total Assets
        D = Market Cap / Total Liabilities
        E = Sales / Total Assets
    
    Interpretation:
        Z > 2.99: Safe Zone
        1.81 < Z < 2.99: Grey Zone
        Z < 1.81: Distress Zone
    
    Returns:
        Dict with z_score and risk_zone
    """
    if total_assets is None or total_assets == 0:
        return {"z_score": None, "risk_zone": "INSUFFICIENT_DATA"}
    if total_liabilities is None or total_liabilities == 0:
        return {"z_score": None, "risk_zone": "INSUFFICIENT_DATA"}
    
    # Handle None values with 0 fallback
    wc = working_capital or 0
    re = retained_earnings or 0
    eb = ebit or 0
    mc = market_cap or 0
    sl = sales or 0
    
    A = wc / total_assets
    B = re / total_assets
    C = eb / total_assets
    D = mc / total_liabilities
    E = sl / total_assets
    
    z_score = 1.2 * A + 1.4 * B + 3.3 * C + 0.6 * D + 1.0 * E
    
    if z_score > 2.99:
        risk_zone = "SAFE"
    elif z_score > 1.81:
        risk_zone = "GREY"
    else:
        risk_zone = "DISTRESS"
    
    return {
        "z_score": round(z_score, 2),
        "risk_zone": risk_zone,
        "components": {
            "A_working_capital_ratio": round(A, 4),
            "B_retained_earnings_ratio": round(B, 4),
            "C_ebit_ratio": round(C, 4),
            "D_market_equity_ratio": round(D, 4),
            "E_asset_turnover": round(E, 4)
        }
    }


def calculate_cash_runway(cash: float, monthly_burn: float) -> Optional[int]:
    """
    Cash Runway = Cash / Monthly Burn Rate
    Used for pre-profit companies (Deep Tech, early-stage SaaS).
    
    Args:
        cash: Current cash and equivalents
        monthly_burn: Average monthly cash burn (positive number)
    
    Returns:
        Months of runway (None if not applicable or infinite)
    """
    if cash is None or monthly_burn is None:
        return None
    if monthly_burn <= 0:
        return None  # Company is cash-flow positive, runway is infinite
    return int(cash / monthly_burn)


def calculate_accruals_ratio(
    net_income: float,
    operating_cash_flow: float,
    avg_total_assets: float
) -> Dict[str, Any]:
    """
    Accruals Ratio = (Net Income - Operating Cash Flow) / Average Total Assets
    
    High accruals (> 10%) may indicate earnings quality issues.
    Low or negative accruals suggest high-quality, cash-backed earnings.
    
    Returns:
        Dict with ratio and quality assessment
    """
    if avg_total_assets is None or avg_total_assets == 0:
        return {"ratio": None, "quality": "INSUFFICIENT_DATA"}
    if net_income is None or operating_cash_flow is None:
        return {"ratio": None, "quality": "INSUFFICIENT_DATA"}
    
    accruals = net_income - operating_cash_flow
    ratio = accruals / avg_total_assets
    
    if ratio > 0.10:
        quality = "LOW_QUALITY"
    elif ratio > 0.05:
        quality = "MODERATE"
    else:
        quality = "HIGH_QUALITY"
    
    return {
        "ratio": round(ratio, 4),
        "accruals": round(accruals, 2),
        "quality": quality
    }


def calculate_revenue_growth(current_revenue: float, prior_revenue: float) -> Optional[float]:
    """
    YoY Revenue Growth = (Current - Prior) / Prior * 100
    
    Returns:
        Growth as percentage (e.g., 25.5 for 25.5%)
    """
    if prior_revenue is None or prior_revenue == 0:
        return None
    if current_revenue is None:
        return None
    return ((current_revenue - prior_revenue) / abs(prior_revenue)) * 100


def calculate_ebitda_margin(ebitda: float, revenue: float) -> Optional[float]:
    """
    EBITDA Margin = EBITDA / Revenue * 100
    
    Returns:
        Margin as percentage (e.g., 25.5 for 25.5%)
    """
    if revenue is None or revenue == 0:
        return None
    if ebitda is None:
        return None
    return (ebitda / revenue) * 100


def compute_all_metrics(financials: Dict[str, Any]) -> Dict[str, Any]:
    """
    Master function to compute all metrics from comprehensive financial data.
    
    Args:
        financials: Dict containing structured financial data with keys:
            - income_statement: DataFrame with multi-year data
            - balance_sheet: DataFrame with multi-year data
            - cash_flow: DataFrame with multi-year data
            - info: Dict with current market data
    
    Returns:
        Dict with all computed metrics
    """
    result = {
        "rule_of_40": None,
        "roic": None,
        "altman_z": None,
        "cash_runway_months": None,
        "accruals": None,
        "revenue_growth_yoy": None,
        "ebitda_margin": None,
        "gross_margin_pct": None,
        "computation_errors": []
    }
    
    try:
        info = financials.get("info", {})
        income = financials.get("income_statement", {})
        balance = financials.get("balance_sheet", {})
        cashflow = financials.get("cash_flow", {})
        
        # Extract key values from most recent year
        revenue = income.get("Total Revenue", [None])[0] if isinstance(income.get("Total Revenue"), list) else income.get("Total Revenue")
        prior_revenue = income.get("Total Revenue", [None, None])[1] if isinstance(income.get("Total Revenue"), list) and len(income.get("Total Revenue", [])) > 1 else None
        net_income = income.get("Net Income", [None])[0] if isinstance(income.get("Net Income"), list) else income.get("Net Income")
        ebit = income.get("EBIT", [None])[0] if isinstance(income.get("EBIT"), list) else income.get("EBIT")
        ebitda = income.get("EBITDA", [None])[0] if isinstance(income.get("EBITDA"), list) else income.get("EBITDA")
        
        total_assets = balance.get("Total Assets", [None])[0] if isinstance(balance.get("Total Assets"), list) else balance.get("Total Assets")
        total_liabilities = balance.get("Total Liabilities Net Minority Interest", [None])[0] if isinstance(balance.get("Total Liabilities Net Minority Interest"), list) else balance.get("Total Liabilities Net Minority Interest")
        total_equity = balance.get("Total Equity Gross Minority Interest", [None])[0] if isinstance(balance.get("Total Equity Gross Minority Interest"), list) else balance.get("Total Equity Gross Minority Interest")
        cash = balance.get("Cash And Cash Equivalents", [None])[0] if isinstance(balance.get("Cash And Cash Equivalents"), list) else balance.get("Cash And Cash Equivalents")
        total_debt = balance.get("Total Debt", [None])[0] if isinstance(balance.get("Total Debt"), list) else balance.get("Total Debt")
        working_capital = balance.get("Working Capital", [None])[0] if isinstance(balance.get("Working Capital"), list) else balance.get("Working Capital")
        retained_earnings = balance.get("Retained Earnings", [None])[0] if isinstance(balance.get("Retained Earnings"), list) else balance.get("Retained Earnings")
        
        ocf = cashflow.get("Operating Cash Flow", [None])[0] if isinstance(cashflow.get("Operating Cash Flow"), list) else cashflow.get("Operating Cash Flow")
        
        market_cap = info.get("marketCap")

        # Gross margin (prefer yfinance 'gross_margins' in info; it is typically a fraction)
        try:
            gross_margins = info.get("gross_margins")
            if isinstance(gross_margins, (int, float)):
                result["gross_margin_pct"] = float(gross_margins) * 100.0
            else:
                # fallback: compute from income statement when available
                gp = income.get("Gross Profit", [None])[0] if isinstance(income.get("Gross Profit"), list) else income.get("Gross Profit")
                if gp is not None and revenue:
                    result["gross_margin_pct"] = (float(gp) / float(revenue)) * 100.0
        except Exception:
            pass
        
        # Calculate Revenue Growth
        result["revenue_growth_yoy"] = calculate_revenue_growth(revenue, prior_revenue)
        
        # Calculate EBITDA Margin
        result["ebitda_margin"] = calculate_ebitda_margin(ebitda, revenue)
        
        # Rule of 40
        if result["revenue_growth_yoy"] is not None and result["ebitda_margin"] is not None:
            result["rule_of_40"] = calculate_rule_of_40(result["revenue_growth_yoy"], result["ebitda_margin"])
        
        # ROIC
        if ebit and total_equity and total_debt and cash:
            # Estimate NOPAT with 21% tax rate
            nopat = ebit * (1 - 0.21)
            invested_capital = (total_equity or 0) + (total_debt or 0) - (cash or 0)
            result["roic"] = calculate_roic(nopat, invested_capital)
            if result["roic"]:
                result["roic"] = round(result["roic"] * 100, 2)  # Convert to percentage
        
        # Altman Z-Score
        result["altman_z"] = calculate_altman_z(
            working_capital=working_capital,
            retained_earnings=retained_earnings,
            ebit=ebit,
            market_cap=market_cap,
            sales=revenue,
            total_assets=total_assets,
            total_liabilities=total_liabilities
        )
        
        # Cash Runway (for cash-burning companies)
        if ocf and ocf < 0 and cash:
            monthly_burn = abs(ocf) / 12
            result["cash_runway_months"] = calculate_cash_runway(cash, monthly_burn)
        
        # Accruals Ratio
        if net_income is not None and ocf is not None and total_assets:
            result["accruals"] = calculate_accruals_ratio(net_income, ocf, total_assets)
        
    except Exception as e:
        result["computation_errors"].append(f"Error computing metrics: {str(e)}")
    
    return result
