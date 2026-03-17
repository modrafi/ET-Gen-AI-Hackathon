import os
import google.generativeai as genai


class AIAgent:
    """
    Generates plain-English portfolio analysis using Google Gemini API.
    Gemini 1.5 Flash is FREE (1M tokens/day limit).
    Get key at: https://aistudio.google.com/apikey
    """

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and api_key != "your_gemini_api_key_here":
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel("gemini-1.5-flash")
            self.ai_enabled = True
        else:
            self.ai_enabled = False

    def generate_report(self, funds: list, overlap_data: dict,
                        avg_xirr: float, health_score: int) -> str:
        """Generates an AI narrative report for the portfolio"""

        if self.ai_enabled:
            return self._generate_with_gemini(funds, overlap_data, avg_xirr, health_score)
        else:
            return self._generate_rule_based(funds, overlap_data, avg_xirr, health_score)

    def _generate_with_gemini(self, funds, overlap_data, avg_xirr, health_score) -> str:
        """Use Gemini to generate a personalised narrative"""

        fund_summary = "\n".join([
            f"- {f['scheme_name']}: XIRR {f['xirr']}%, "
            f"Expense Ratio {f.get('expense_ratio', 1.5)}%, "
            f"Alpha vs benchmark: {f.get('alpha', 0)}%"
            for f in funds
        ])

        overlap_summary = ""
        for pair in overlap_data.get("high_overlap_pairs", [])[:2]:
            overlap_summary += f"- {pair['fund1']} & {pair['fund2']}: {pair['overlap_pct']}% overlap\n"

        prompt = f"""You are an expert Indian mutual fund advisor at Economic Times.
Analyse this portfolio and give a crisp, actionable 3-paragraph report in plain English.

PORTFOLIO DATA:
Health Score: {health_score}/100
Average XIRR: {avg_xirr}%
Funds:
{fund_summary}

High Overlap Pairs:
{overlap_summary or "None detected"}

Write:
1. Paragraph 1: Overall portfolio verdict (2-3 sentences)
2. Paragraph 2: Biggest strength and biggest weakness
3. Paragraph 3: Top 2 specific actions the investor should take NOW

Keep it under 150 words. Use ₹ symbol for amounts. Be direct and actionable, not generic."""

        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return self._generate_rule_based(funds, overlap_data, avg_xirr, health_score)

    def _generate_rule_based(self, funds, overlap_data, avg_xirr, health_score) -> str:
        """Fallback: rule-based report if Gemini key not set"""

        total_value = sum(f["current_value"] for f in funds)
        total_invested = sum(f["invested"] for f in funds)
        gain = total_value - total_invested
        avg_expense = sum(f.get("expense_ratio", 1.5) for f in funds) / len(funds)

        grade = "Excellent" if health_score >= 80 else "Good" if health_score >= 60 else "Needs attention"

        underperformers = [f for f in funds if f.get("alpha", 0) < -1]
        outperformers = [f for f in funds if f.get("alpha", 0) > 2]

        max_overlap = overlap_data.get("max_overlap_pct", 0)
        overlap_text = ""
        if max_overlap > 50:
            pair = overlap_data["high_overlap_pairs"][0]
            overlap_text = (f" However, <strong>{pair['fund1']}</strong> and "
                           f"<strong>{pair['fund2']}</strong> share {pair['overlap_pct']}% "
                           f"common stocks — your portfolio is less diversified than it looks.")

        perf_text = ""
        if outperformers:
            perf_text = (f"<strong>{outperformers[0]['scheme_name'].split(' Fund')[0]}</strong> "
                        f"is your star performer with {outperformers[0]['xirr']}% XIRR, "
                        f"beating its benchmark by {outperformers[0]['alpha']}%.")

        action_text = ""
        if underperformers:
            u = underperformers[0]
            action_text = (f"Exit <strong>{u['scheme_name'].split(' Fund')[0]}</strong> "
                          f"which is trailing its benchmark by {abs(u['alpha'])}% per year. ")
        if avg_expense > 1.5:
            saving = round(total_value * (avg_expense - 0.5) / 100)
            action_text += (f"Switch to Direct plans — you're losing "
                           f"₹{saving:,}/year in unnecessary expense ratios.")

        return (
            f"Your portfolio of ₹{total_value:,.0f} has a health score of "
            f"<strong>{health_score}/100 ({grade})</strong>, delivering a true XIRR of "
            f"<strong>{avg_xirr}%</strong> vs the Nifty 50's ~12.8%. "
            f"Total gain: ₹{gain:,.0f} ({round(gain/total_invested*100, 1)}%).{overlap_text} "
            f"{perf_text} "
            f"<strong>Immediate actions:</strong> {action_text}"
        )
