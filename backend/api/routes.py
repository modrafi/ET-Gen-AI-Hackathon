from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import tempfile, os

from agents.parser_agent import ParserAgent
from agents.xirr_agent import XIRRAgent
from agents.overlap_agent import OverlapAgent
from agents.benchmark_agent import BenchmarkAgent
from agents.ai_agent import AIAgent

router = APIRouter()

# ── Demo portfolio (used when no PDF uploaded) ──────────────────────────────
DEMO_PORTFOLIO = {
    "investor_name": "Demo Investor",
    "funds": [
        {"scheme_name": "Axis Bluechip Fund Growth", "isin": "INF846K01DP8",
         "units": 312.45, "nav": 52.34, "invested": 12000,
         "transactions": [
             {"date": "2021-03-01", "type": "buy", "amount": 5000, "nav": 35.20},
             {"date": "2021-09-01", "type": "buy", "amount": 5000, "nav": 40.10},
             {"date": "2022-03-01", "type": "buy", "amount": 2000, "nav": 44.50},
         ]},
        {"scheme_name": "Mirae Asset Large Cap Fund Growth", "isin": "INF769K01DM9",
         "units": 198.22, "nav": 92.18, "invested": 15000,
         "transactions": [
             {"date": "2021-01-01", "type": "buy", "amount": 8000, "nav": 68.50},
             {"date": "2022-01-01", "type": "buy", "amount": 7000, "nav": 78.20},
         ]},
        {"scheme_name": "Parag Parikh Flexi Cap Fund Growth", "isin": "INF879O01019",
         "units": 445.10, "nav": 72.45, "invested": 25000,
         "transactions": [
             {"date": "2020-06-01", "type": "buy", "amount": 10000, "nav": 35.00},
             {"date": "2021-06-01", "type": "buy", "amount": 10000, "nav": 50.00},
             {"date": "2022-06-01", "type": "buy", "amount": 5000, "nav": 60.00},
         ]},
        {"scheme_name": "HDFC Mid-Cap Opportunities Fund Growth", "isin": "INF179K01VQ8",
         "units": 156.80, "nav": 145.20, "invested": 18000,
         "transactions": [
             {"date": "2021-04-01", "type": "buy", "amount": 10000, "nav": 110.50},
             {"date": "2022-04-01", "type": "buy", "amount": 8000, "nav": 130.00},
         ]},
        {"scheme_name": "SBI Large & Midcap Fund Growth", "isin": "INF200K01VU1",
         "units": 220.50, "nav": 38.90, "invested": 8000,
         "transactions": [
             {"date": "2022-01-01", "type": "buy", "amount": 5000, "nav": 32.00},
             {"date": "2022-07-01", "type": "buy", "amount": 3000, "nav": 35.00},
         ]},
    ]
}


@router.post("/analyse")
async def analyse_portfolio(file: UploadFile = File(None)):
    """
    Main endpoint — accepts CAMS/KFintech PDF or runs on demo data.
    Returns full portfolio analysis.
    """
    try:
        # Step 1: Parse PDF or use demo
        if file and file.filename:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                content = await file.read()
                tmp.write(content)
                tmp_path = tmp.name
            parser = ParserAgent()
            portfolio = parser.parse(tmp_path)
            os.unlink(tmp_path)
        else:
            portfolio = DEMO_PORTFOLIO

        funds = portfolio["funds"]

        # Step 2: Calculate XIRR for each fund
        xirr_agent = XIRRAgent()
        for fund in funds:
            current_value = fund["units"] * fund["nav"]
            fund["current_value"] = round(current_value, 2)
            fund["xirr"] = xirr_agent.calculate(fund["transactions"], current_value)
            fund["gain_loss"] = round(current_value - fund["invested"], 2)
            fund["gain_pct"] = round((fund["gain_loss"] / fund["invested"]) * 100, 2)

        # Step 3: Expense ratios from AMFI
        from utils.amfi_data import get_expense_ratios
        expense_data = get_expense_ratios([f["scheme_name"] for f in funds])
        for fund in funds:
            fund["expense_ratio"] = expense_data.get(fund["scheme_name"], 1.5)

        # Step 4: Overlap analysis
        overlap_agent = OverlapAgent()
        overlap_data = overlap_agent.calculate(funds)

        # Step 5: Benchmark comparison
        bench_agent = BenchmarkAgent()
        for fund in funds:
            fund["benchmark_return"] = bench_agent.get_benchmark_return(fund["scheme_name"])
            fund["alpha"] = round(fund["xirr"] - fund["benchmark_return"], 2)

        # Step 6: Portfolio-level stats
        total_invested = sum(f["invested"] for f in funds)
        total_value = sum(f["current_value"] for f in funds)
        avg_xirr = round(sum(f["xirr"] for f in funds) / len(funds), 2)
        avg_expense = round(sum(f["expense_ratio"] for f in funds) / len(funds), 2)

        # Step 7: Health score (0-100)
        health_score = _calculate_health_score(funds, overlap_data, avg_expense)

        # Step 8: AI narrative
        ai_agent = AIAgent()
        narrative = ai_agent.generate_report(funds, overlap_data, avg_xirr, health_score)

        # Step 9: Action items
        actions = _generate_actions(funds, overlap_data, avg_expense)

        return JSONResponse({
            "investor_name": portfolio.get("investor_name", "Investor"),
            "total_invested": total_invested,
            "total_value": round(total_value, 2),
            "total_gain": round(total_value - total_invested, 2),
            "avg_xirr": avg_xirr,
            "avg_expense_ratio": avg_expense,
            "health_score": health_score,
            "funds": funds,
            "overlap": overlap_data,
            "ai_narrative": narrative,
            "actions": actions,
            "allocation": _get_allocation(funds),
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _calculate_health_score(funds, overlap_data, avg_expense):
    score = 100
    # Deduct for high overlap
    if overlap_data.get("max_overlap_pct", 0) > 60:
        score -= 20
    elif overlap_data.get("max_overlap_pct", 0) > 40:
        score -= 10
    # Deduct for high expense ratio
    if avg_expense > 2.0:
        score -= 20
    elif avg_expense > 1.5:
        score -= 10
    # Deduct for underperformers
    underperformers = [f for f in funds if f.get("alpha", 0) < -1]
    score -= len(underperformers) * 8
    return max(0, min(100, score))


def _generate_actions(funds, overlap_data, avg_expense):
    actions = []

    # Underperformers
    for f in funds:
        if f.get("alpha", 0) < -2:
            actions.append({
                "priority": "high",
                "icon": "🔴",
                "title": f"Exit {f['scheme_name'].split(' Fund')[0]}",
                "detail": f"Trailing benchmark by {abs(f['alpha'])}% p.a. Consider switching to a better fund."
            })

    # High overlap
    pairs = overlap_data.get("high_overlap_pairs", [])
    for pair in pairs:
        actions.append({
            "priority": "medium",
            "icon": "🟡",
            "title": f"High overlap: {pair['fund1']} & {pair['fund2']}",
            "detail": f"{pair['overlap_pct']}% common stocks. Consolidate to reduce duplication."
        })

    # Expense ratio
    for f in funds:
        if f.get("expense_ratio", 0) > 1.5:
            saving = round(f["current_value"] * (f["expense_ratio"] - 0.5) / 100, 0)
            actions.append({
                "priority": "medium",
                "icon": "🟢",
                "title": f"Switch {f['scheme_name'].split(' Fund')[0]} to Direct plan",
                "detail": f"Save approx ₹{int(saving):,}/year in expense ratio."
            })

    # LTCG opportunity
    actions.append({
        "priority": "low",
        "icon": "🔵",
        "title": "Book ₹1L LTCG before March 31",
        "detail": "Equity gains up to ₹1 lakh/year are tax-free. Harvest gains strategically."
    })

    return actions[:6]  # Top 6 actions only


def _get_allocation(funds):
    categories = {}
    for f in funds:
        name = f["scheme_name"].lower()
        if "large cap" in name or "bluechip" in name:
            cat = "Large Cap"
        elif "mid cap" in name or "midcap" in name:
            cat = "Mid Cap"
        elif "small cap" in name or "smallcap" in name:
            cat = "Small Cap"
        elif "flexi" in name or "multi cap" in name:
            cat = "Flexi Cap"
        elif "debt" in name or "liquid" in name:
            cat = "Debt"
        else:
            cat = "Other"
        categories[cat] = categories.get(cat, 0) + f["current_value"]

    total = sum(categories.values())
    return {k: round(v / total * 100, 1) for k, v in categories.items()}
