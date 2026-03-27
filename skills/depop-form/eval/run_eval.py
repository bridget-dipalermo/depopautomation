"""
Eval runner for the depop-form skill.

Usage:
    cd /Users/bridgetdipalermo/depop/depop-autolist
    python skills/depop-form/eval/run_eval.py [--case womens_dress]

Runs each case in eval/cases/, fills the form, verifies fields, saves screenshots.
Does NOT submit by default (auto_submit=false in cases).
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(ROOT))

from depop_autolist.browser.auth import ensure_logged_in
from depop_autolist.browser.driver import make_driver
from skills.depop_form.scripts.poster import post_listing, _verify_form

CASES_DIR = Path(__file__).parent / "cases"
RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def run_case(driver, case_path: Path) -> dict:
    listing = json.loads(case_path.read_text())
    group_id = listing.get("group_id", case_path.stem)
    auto_submit = listing.get("auto_submit", False)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_dir = RESULTS_DIR / f"{group_id}_{timestamp}"

    print(f"\n{'='*50}")
    print(f"Case: {case_path.name}")
    print(f"  title:     {listing.get('title')}")
    print(f"  price:     ${listing.get('price_usd')}")
    print(f"  category:  {listing.get('category_label', listing.get('category'))}")
    print(f"  condition: {listing.get('condition_label', listing.get('condition'))}")
    print(f"  submit:    {auto_submit}")

    result = {"case": case_path.name, "passed": False, "errors": [], "url": None}

    try:
        url = post_listing(
            driver,
            listing,
            auto_submit=auto_submit,
            screenshot_dir=screenshot_dir,
        )
        result["url"] = url
        result["passed"] = True
        print(f"  PASS — URL: {url}")
    except RuntimeError as e:
        result["errors"].append(str(e))
        print(f"  FAIL — {e}")

        # Run verification to get field-level detail
        try:
            field_errors = _verify_form(driver)
            result["errors"].extend(field_errors)
            print(f"  Field errors: {field_errors}")
        except Exception:
            pass

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", help="Run a specific case by filename stem (e.g. womens_dress)")
    args = parser.parse_args()

    # Load cases
    if args.case:
        cases = [CASES_DIR / f"{args.case}.json"]
        if not cases[0].exists():
            print(f"Case not found: {cases[0]}")
            sys.exit(1)
    else:
        cases = sorted(CASES_DIR.glob("*.json"))

    if not cases:
        print("No cases found in eval/cases/")
        sys.exit(1)

    print(f"Running {len(cases)} eval case(s)...")

    driver = make_driver()
    ensure_logged_in(driver)

    results = []
    for case_path in cases:
        result = run_case(driver, case_path)
        results.append(result)
        time.sleep(2)

    driver.quit()

    # Summary
    passed = sum(1 for r in results if r["passed"])
    print(f"\n{'='*50}")
    print(f"Results: {passed}/{len(results)} passed")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"  [{status}] {r['case']}" + (f" — {r['errors']}" if r["errors"] else ""))

    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
