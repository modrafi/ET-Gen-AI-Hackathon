import numpy as np
from scipy.optimize import brentq
from datetime import datetime


class XIRRAgent:
    """
    Calculates Extended Internal Rate of Return (XIRR).
    This is the TRUE annualised return accounting for timing of each SIP/lumpsum.
    Much more accurate than simple point-to-point returns.
    """

    def calculate(self, transactions: list, current_value: float) -> float:
        """
        transactions: list of {date, type, amount}
        current_value: current market value of holdings
        Returns XIRR as a percentage (e.g. 14.3 means 14.3%)
        """
        if not transactions:
            return 0.0

        cashflows = []

        for tx in transactions:
            try:
                date = datetime.strptime(tx["date"], "%Y-%m-%d")
                amount = float(tx["amount"])
                if tx["type"] == "buy":
                    cashflows.append((date, -amount))   # outflow (negative)
                elif tx["type"] == "sell":
                    cashflows.append((date, amount))    # inflow (positive)
            except Exception:
                continue

        if not cashflows:
            return 0.0

        # Add current value as final inflow (today)
        cashflows.append((datetime.now(), current_value))

        try:
            xirr = self._xirr(cashflows)
            # Clamp to reasonable bounds (-50% to +100%)
            return round(max(-50.0, min(100.0, xirr * 100)), 2)
        except Exception:
            return self._fallback_return(cashflows)

    def _xirr(self, cashflows: list) -> float:
        """Newton-Raphson + Brent's method for XIRR"""
        dates = [cf[0] for cf in cashflows]
        amounts = [cf[1] for cf in cashflows]
        base_date = dates[0]

        def npv(rate):
            if rate <= -1:
                return float('inf')
            total = 0.0
            for i, (d, a) in enumerate(zip(dates, amounts)):
                days = (d - base_date).days
                years = days / 365.0
                total += a / ((1 + rate) ** years)
            return total

        try:
            return brentq(npv, -0.999, 10.0, maxiter=1000, xtol=1e-8)
        except Exception:
            # Try newton fallback
            rate = 0.1
            for _ in range(100):
                f_val = npv(rate)
                # Numerical derivative
                h = 1e-6
                f_prime = (npv(rate + h) - npv(rate - h)) / (2 * h)
                if abs(f_prime) < 1e-10:
                    break
                rate = rate - f_val / f_prime
                if abs(f_val) < 1e-8:
                    break
            return rate

    def _fallback_return(self, cashflows: list) -> float:
        """Simple CAGR fallback if XIRR fails"""
        if len(cashflows) < 2:
            return 0.0
        invested = abs(sum(a for _, a in cashflows if a < 0))
        current = cashflows[-1][1]
        if invested == 0:
            return 0.0
        days = (cashflows[-1][0] - cashflows[0][0]).days
        if days <= 0:
            return 0.0
        years = days / 365.0
        cagr = ((current / invested) ** (1 / years) - 1) * 100
        return round(cagr, 2)
