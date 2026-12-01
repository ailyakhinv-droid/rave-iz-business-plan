#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    metrics = json.loads((ROOT / "outputs" / "key_metrics.json").read_text(encoding="utf-8"))
    checks = [
        ("docs/business_plan/07_commercial_model.md", f"{metrics['revenue_rub'] / 1e6:,.1f}".replace(",", " ").replace(".", ",")),
        ("docs/business_plan/08_operations.md", f"{metrics['stabilized_ebitda_rub'] / 1e6:.1f}".replace(".", ",")),
        ("docs/business_plan/11_financing_model.md", f"{metrics['project_npv'] / 1e9:.2f}".replace(".", ",").replace("-", "−")),
        ("docs/business_plan/11_financing_model.md", f"{metrics['equity_npv'] / 1e9:.2f}".replace(".", ",").replace("-", "−")),
        ("docs/business_plan/03_market_demand.md", f"{metrics['hotel_arrivals']:,.0f}".replace(",", " ")),
    ]
    if args.control:
        checks[0] = (checks[0][0], "НАМЕРЕННО_НЕВЕРНОЕ_ЗНАЧЕНИЕ")
    failed = []
    for relative, expected in checks:
        text = (ROOT / relative).read_text(encoding="utf-8")
        if expected not in text:
            failed.append((relative, expected))
    if failed:
        for relative, expected in failed:
            print(f"FAIL {relative}: нет {expected}")
        raise SystemExit(1)
    print(f"OK: {len(checks)}/{len(checks)} ключевых чисел совпадают с моделью")


if __name__ == "__main__":
    main()
