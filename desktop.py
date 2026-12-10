"""Interactive worksheet backed by the deterministic tariff calculator."""
from pathlib import Path
from app import parse_rules, quote
from ui_kit import Window, action, field, launch, panel, text


def create():
    win = Window("TARIFF LAB   /   CAT 16", "Refund worksheet", "Cancellation penalties   /   Synthetic domestic fare records", "#873e22", "#fff4e5", "#43291e", "DejaVu Serif")
    rules = parse_rules(Path(__file__).with_name("tariffs.txt"))
    receipt = panel(win.body, "Settlement estimate", True)
    amount = text("", "metric")
    lines = text("")
    receipt.addWidget(amount)
    receipt.addWidget(lines)
    receipt.addStretch()
    form = panel(win.body, "Fare inputs")
    gross = field(form, "Gross fare · INR", "8000")
    hours = field(form, "Hours until departure", "12")
    waiver = field(form, "Verified medical waiver", ["No", "Yes"])

    def calculate():
        result = quote(rules, "AI", "DOMESTIC", "CANCEL", int(gross.text()), int(hours.text()), waiver.currentText() == "Yes")
        amount.setText(f'INR {result["refund"]:,}')
        lines.setText(f'Air India  /  Domestic cancellation\n\nAirline penalty     INR {result["airline_penalty"]:,}\n\nAgency fee           INR {result["agency_fee"]:,}')
        win.feedback.setText("Calculated with the matching carrier, market and cancellation rule.")

    action(form, "Calculate refund", lambda: win.attempt(calculate))
    calculate()
    return win


if __name__ == "__main__":
    launch(create)
