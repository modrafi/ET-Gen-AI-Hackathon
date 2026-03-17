import requests


# Known stock overlaps between popular Indian mutual funds
# In production: fetch from ET Markets API or Value Research
FUND_HOLDINGS = {
    "axis bluechip": ["HDFC Bank", "Infosys", "TCS", "ICICI Bank", "Kotak Bank",
                       "Bajaj Finance", "Titan", "Asian Paints", "HUL", "Reliance"],
    "mirae asset large cap": ["HDFC Bank", "Infosys", "TCS", "ICICI Bank", "Kotak Bank",
                               "Reliance", "Bajaj Finance", "L&T", "HUL", "Maruti"],
    "parag parikh flexi cap": ["Bajaj Holdings", "ITC", "Coal India", "HDFC Bank",
                                "Power Grid", "ONGC", "Alphabet", "Meta", "Microsoft", "Amazon"],
    "hdfc mid-cap opportunities": ["Cholamandalam", "Persistent Systems", "Coforge",
                                    "Ajanta Pharma", "Aarti Industries", "Tata Elxsi",
                                    "Max Healthcare", "Birla Soft", "Mphasis", "CRISIL"],
    "sbi large & midcap": ["HDFC Bank", "Infosys", "ICICI Bank", "Reliance",
                            "L&T", "Bajaj Finance", "TCS", "Hindustan Zinc",
                            "NTPC", "Power Finance Corp"],
    "default": ["HDFC Bank", "Infosys", "TCS", "Reliance", "ICICI Bank"]
}


class OverlapAgent:
    """
    Detects stock-level overlap between mutual funds in the portfolio.
    High overlap = portfolio is less diversified than it appears.
    """

    def calculate(self, funds: list) -> dict:
        holdings = {}
        for fund in funds:
            key = self._normalize_name(fund["scheme_name"])
            holdings[fund["scheme_name"]] = self._get_holdings(key)

        # Find overlapping pairs
        fund_names = list(holdings.keys())
        pairs = []

        for i in range(len(fund_names)):
            for j in range(i + 1, len(fund_names)):
                f1, f2 = fund_names[i], fund_names[j]
                h1, h2 = set(holdings[f1]), set(holdings[f2])

                if not h1 or not h2:
                    continue

                common = h1 & h2
                overlap_pct = round(len(common) / min(len(h1), len(h2)) * 100, 1)

                if overlap_pct > 20:
                    pairs.append({
                        "fund1": f1.split(" Fund")[0],
                        "fund2": f2.split(" Fund")[0],
                        "overlap_pct": overlap_pct,
                        "common_stocks": sorted(list(common))[:5],  # top 5
                    })

        pairs.sort(key=lambda x: x["overlap_pct"], reverse=True)
        max_overlap = pairs[0]["overlap_pct"] if pairs else 0

        # Portfolio-wide duplication score
        all_stocks = []
        for h in holdings.values():
            all_stocks.extend(h)
        unique = len(set(all_stocks))
        total = len(all_stocks)
        duplication_score = round((1 - unique / max(total, 1)) * 100, 1) if total > 0 else 0

        return {
            "high_overlap_pairs": pairs,
            "max_overlap_pct": max_overlap,
            "duplication_score": duplication_score,
            "fund_holdings": {k: list(v) for k, v in holdings.items()},
        }

    def _normalize_name(self, scheme_name: str) -> str:
        name = scheme_name.lower()
        for key in FUND_HOLDINGS:
            if key in name:
                return key
        return "default"

    def _get_holdings(self, key: str) -> list:
        """
        In production: call ET Markets API or mfapi.in for live holdings.
        For hackathon: use static data above.
        """
        return FUND_HOLDINGS.get(key, FUND_HOLDINGS["default"])
