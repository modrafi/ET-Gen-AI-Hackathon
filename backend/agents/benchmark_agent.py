import yfinance as yf
from datetime import datetime, timedelta


# Fund category → benchmark index mapping
BENCHMARK_MAP = {
    "large cap": "^NSEI",       # Nifty 50
    "bluechip": "^NSEI",
    "mid cap": "NIFTYMIDCAP150.NS",
    "midcap": "NIFTYMIDCAP150.NS",
    "small cap": "NIFTYSMALLCAP250.NS",
    "flexi cap": "^NSEI",
    "multi cap": "^NSEI",
    "large & midcap": "^NSEI",
    "debt": "^IRX",
    "liquid": "^IRX",
}

# Cache to avoid repeated API calls
_cache = {}


class BenchmarkAgent:
    """
    Compares fund XIRR against the appropriate benchmark index.
    Uses Yahoo Finance (free) for index data.
    """

    def get_benchmark_return(self, scheme_name: str, years: int = 3) -> float:
        """Returns benchmark CAGR over the specified period"""
        ticker = self._get_benchmark_ticker(scheme_name)

        cache_key = f"{ticker}_{years}"
        if cache_key in _cache:
            return _cache[cache_key]

        try:
            end = datetime.now()
            start = end - timedelta(days=years * 365)

            data = yf.download(ticker, start=start, end=end,
                               progress=False, auto_adjust=True)

            if data.empty or len(data) < 10:
                return self._fallback_return(scheme_name)

            start_price = float(data["Close"].iloc[0])
            end_price = float(data["Close"].iloc[-1])

            if start_price <= 0:
                return self._fallback_return(scheme_name)

            cagr = ((end_price / start_price) ** (1 / years) - 1) * 100
            result = round(cagr, 2)
            _cache[cache_key] = result
            return result

        except Exception:
            return self._fallback_return(scheme_name)

    def _get_benchmark_ticker(self, scheme_name: str) -> str:
        name_lower = scheme_name.lower()
        for key, ticker in BENCHMARK_MAP.items():
            if key in name_lower:
                return ticker
        return "^NSEI"  # Default: Nifty 50

    def _fallback_return(self, scheme_name: str) -> float:
        """Hardcoded fallback if Yahoo Finance fails"""
        name_lower = scheme_name.lower()
        if "mid cap" in name_lower or "midcap" in name_lower:
            return 16.2
        if "small cap" in name_lower:
            return 18.5
        if "large" in name_lower or "bluechip" in name_lower:
            return 12.8
        return 13.5
