import pdfplumber
import re
from datetime import datetime


class ParserAgent:
    """
    Parses CAMS and KFintech mutual fund PDF statements.
    Extracts: fund names, transactions (date, type, amount, nav), units, current NAV.
    """

    def parse(self, pdf_path: str) -> dict:
        text = self._extract_text(pdf_path)
        source = self._detect_source(text)

        if source == "CAMS":
            return self._parse_cams(text)
        elif source == "KFINTECH":
            return self._parse_kfintech(text)
        else:
            return self._parse_generic(text)

    def _extract_text(self, pdf_path: str) -> str:
        pages = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    pages.append(t)
        return "\n".join(pages)

    def _detect_source(self, text: str) -> str:
        if "CAMS" in text or "Computer Age Management" in text:
            return "CAMS"
        if "KFintech" in text or "Karvy" in text:
            return "KFINTECH"
        return "GENERIC"

    def _parse_cams(self, text: str) -> dict:
        """Parse CAMS statement format"""
        investor_name = self._extract_investor_name(text)
        funds = []

        # Split by fund sections — CAMS uses fund name followed by folio
        fund_blocks = re.split(r'\n(?=[A-Z][A-Za-z\s]+Fund)', text)

        for block in fund_blocks:
            fund = self._extract_fund_data(block)
            if fund:
                funds.append(fund)

        return {"investor_name": investor_name, "funds": funds, "source": "CAMS"}

    def _parse_kfintech(self, text: str) -> dict:
        """Parse KFintech statement format"""
        investor_name = self._extract_investor_name(text)
        funds = []

        fund_blocks = re.split(r'\n(?=Scheme\s*:)', text)
        for block in fund_blocks:
            fund = self._extract_fund_data(block)
            if fund:
                funds.append(fund)

        return {"investor_name": investor_name, "funds": funds, "source": "KFINTECH"}

    def _parse_generic(self, text: str) -> dict:
        """Fallback generic parser"""
        investor_name = self._extract_investor_name(text)
        funds = []
        blocks = re.split(r'\n{2,}', text)
        for block in blocks:
            fund = self._extract_fund_data(block)
            if fund:
                funds.append(fund)
        return {"investor_name": investor_name, "funds": funds, "source": "GENERIC"}

    def _extract_investor_name(self, text: str) -> str:
        patterns = [
            r'Name\s*:\s*([A-Z\s]+)',
            r'Investor\s*Name\s*:\s*([A-Z\s]+)',
            r'Mr\.?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'Mrs\.?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                return m.group(1).strip().title()
        return "Investor"

    def _extract_fund_data(self, block: str) -> dict | None:
        """Extract fund data from a text block"""
        # Check if block contains a fund name
        fund_name_match = re.search(
            r'([A-Z][A-Za-z\s\-&]+(?:Fund|Scheme|Plan)[A-Za-z\s\-]*(?:Growth|Dividend|IDCW)?)',
            block
        )
        if not fund_name_match:
            return None

        scheme_name = fund_name_match.group(1).strip()

        # Extract units
        units = 0.0
        units_match = re.search(r'Units\s*[:\-]?\s*([\d,]+\.?\d*)', block, re.IGNORECASE)
        if units_match:
            units = float(units_match.group(1).replace(',', ''))

        # Extract current NAV
        nav = 0.0
        nav_match = re.search(r'NAV\s*[:\-]?\s*[\u20B9Rs\.]*\s*([\d,]+\.?\d+)', block, re.IGNORECASE)
        if nav_match:
            nav = float(nav_match.group(1).replace(',', ''))

        # Extract transactions
        transactions = self._extract_transactions(block)

        # Calculate invested amount from transactions
        invested = sum(t["amount"] for t in transactions if t["type"] == "buy")
        invested -= sum(t["amount"] for t in transactions if t["type"] == "sell")

        if units == 0 or nav == 0 or not transactions:
            return None

        return {
            "scheme_name": scheme_name,
            "units": units,
            "nav": nav,
            "invested": max(invested, 1),
            "transactions": transactions,
        }

    def _extract_transactions(self, block: str) -> list:
        """Extract individual buy/sell transactions"""
        transactions = []

        # Date pattern: DD-MMM-YYYY or DD/MM/YYYY
        tx_pattern = re.compile(
            r'(\d{2}[-/]\w+[-/]\d{4})\s+'           # date
            r'(Purchase|Redemption|SIP|Switch In|Switch Out|Div Reinvest)\s*'  # type
            r'[\u20B9Rs\.]*\s*([\d,]+\.?\d*)\s+'     # amount
            r'([\d,]+\.?\d+)\s+'                       # nav
            r'([\d,]+\.?\d+)',                         # units
            re.IGNORECASE
        )

        for m in tx_pattern.finditer(block):
            date_str = m.group(1)
            tx_type_raw = m.group(2).lower()
            amount = float(m.group(3).replace(',', ''))
            nav = float(m.group(4).replace(',', ''))

            tx_type = "buy"
            if any(x in tx_type_raw for x in ["redemption", "switch out"]):
                tx_type = "sell"

            try:
                # Handle both DD-MMM-YYYY and DD/MM/YYYY
                for fmt in ["%d-%b-%Y", "%d/%m/%Y", "%d-%m-%Y"]:
                    try:
                        date_obj = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue
                else:
                    continue

                transactions.append({
                    "date": date_obj.strftime("%Y-%m-%d"),
                    "type": tx_type,
                    "amount": amount,
                    "nav": nav,
                })
            except Exception:
                continue

        return transactions
