import requests
import re

# AMFI India open data — completely free, no API key needed
AMFI_NAV_URL = "https://www.amfiindia.com/spages/NAVAll.txt"

# Hardcoded expense ratios for common funds (fallback)
# Source: AMFI regular plan expense ratio disclosures
KNOWN_EXPENSE_RATIOS = {
    "axis bluechip": 1.70,
    "mirae asset large cap": 1.60,
    "parag parikh flexi cap": 0.93,
    "hdfc mid-cap opportunities": 1.77,
    "sbi large & midcap": 2.10,
    "hdfc top 100": 1.73,
    "icici prudential bluechip": 1.65,
    "kotak flexicap": 1.64,
    "sbi bluechip": 1.74,
    "nippon india large cap": 1.78,
    "canara robeco bluechip": 1.52,
    "uti nifty 50 index": 0.20,
    "hdfc index nifty 50": 0.20,
    "default": 1.60,
}


def get_expense_ratios(scheme_names: list) -> dict:
    """
    Returns expense ratios for given fund names.
    Uses hardcoded data for hackathon; in production call AMFI API.
    """
    result = {}
    for name in scheme_names:
        key = _normalize(name)
        ratio = KNOWN_EXPENSE_RATIOS.get(key, KNOWN_EXPENSE_RATIOS["default"])
        result[name] = ratio
    return result


def get_nav(scheme_name: str) -> float:
    """Fetch current NAV from mfapi.in (free API)"""
    try:
        # Search for fund
        search_url = f"https://api.mfapi.in/mf/search?q={scheme_name[:20]}"
        resp = requests.get(search_url, timeout=5)
        if resp.status_code != 200:
            return 0.0

        results = resp.json()
        if not results:
            return 0.0

        # Get NAV for first result
        scheme_code = results[0].get("schemeCode")
        nav_url = f"https://api.mfapi.in/mf/{scheme_code}/latest"
        nav_resp = requests.get(nav_url, timeout=5)

        if nav_resp.status_code == 200:
            data = nav_resp.json()
            nav_data = data.get("data", [{}])
            if nav_data:
                return float(nav_data[0].get("nav", 0))
    except Exception:
        pass
    return 0.0


def _normalize(name: str) -> str:
    name = name.lower()
    name = re.sub(r'(growth|dividend|idcw|direct|regular|\(g\)|\(d\))', '', name)
    name = name.strip()
    for key in KNOWN_EXPENSE_RATIOS:
        if key in name:
            return key
    return "default"
