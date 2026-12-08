# -*- coding: utf-8 -*-
"""Extract unique categories, formula patterns, date ranges, and row counts."""

from pathlib import Path
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

OUT = Path(r"G:\RestaurantBusinessAnalytics\docs\data_research\_scratch")


def excel_serial_to_date(n):
    try:
        n = float(n)
        # Excel serial date
        base = datetime(1899, 12, 30)
        return (base + timedelta(days=n)).strftime("%Y-%m-%d")
    except Exception:
        return None


def analyze_one(data):
    result = {
        "file": data["file_name"],
        "sheets": {},
    }
    for s in data["sheets"]:
        name = s["name"]
        info = {
            "max_row": s["max_row"],
            "max_col": s["max_column"],
            "formula_count": s["formula_count"],
            "merged": s["merged_cells"],
            "validations": s["data_validations"],
            "unique_formulas": [],
            "formula_patterns": Counter(),
        }
        # unique formula texts
        fset = []
        seen = set()
        for f in s["formulas"]:
            info["formula_patterns"][f["formula"]] += 1
            if f["formula"] not in seen:
                seen.add(f["formula"])
                fset.append(
                    {
                        "addr": f["addr"],
                        "formula": f["formula"],
                        "cached_value": f["cached_value"],
                    }
                )
        # compress patterns: normalize row numbers roughly by counting template
        templates = Counter()
        for f in s["formulas"]:
            templates[f["formula"]] += 1
        # better: show distinct formula templates by replacing digits in refs partially
        info["unique_formulas_sample"] = fset[:40]
        info["formula_pattern_counts"] = dict(templates)

        # column samples and unique categories
        cols = {}
        for col in s["columns"]:
            letter = col["letter"]
            cols[letter] = {
                "non_empty": col["non_empty_count"],
                "formula_cells": col["formula_cell_count"],
                "types": col["value_types"],
                "formats": col["number_formats"],
                "headers": col["header_candidates"],
                "samples": col["sample_values"][:12],
            }
        info["columns"] = cols

        # From preview, collect category uniques for 支出
        if name == "支出":
            level1 = Counter()
            level2 = Counter()
            dates = []
            amounts = []
            notes = []
            for row in s["preview_rows"]:
                r = row["row"]
                vals = row["value_mode"]
                if r < 3:
                    continue
                if len(vals) >= 5:
                    d, l1, l2, amt, note = vals[0], vals[1], vals[2], vals[3], vals[4]
                    if l1:
                        level1[str(l1)] += 1
                    if l2:
                        level2[str(l2)] += 1
                    if d is not None:
                        dates.append(excel_serial_to_date(d) or d)
                    if amt is not None and not isinstance(amt, str):
                        amounts.append(amt)
                    if note:
                        notes.append(note)
            # also scan all preview beyond - need full scan from columns samples already
            info["level1_counts_preview"] = dict(level1)
            info["level2_counts_preview"] = dict(level2)
            info["date_samples"] = dates[:20]
            info["note_samples"] = notes[:20]

        if name == "收入":
            # detect layout variant
            header = s["preview_rows"][1]["value_mode"] if len(s["preview_rows"]) > 1 else []
            info["header_row2"] = header
            row1 = s["preview_rows"][0]["value_mode"] if s["preview_rows"] else []
            info["row1_values"] = row1
            info["row1_formulas"] = s["preview_rows"][0]["formula_mode"] if s["preview_rows"] else []

            # date range from col A
            dates = []
            for row in s["preview_rows"]:
                if row["row"] < 3:
                    continue
                d = row["value_mode"][0] if row["value_mode"] else None
                if d is not None:
                    dates.append(excel_serial_to_date(d) or d)
            info["income_date_samples"] = dates[:40]
            info["income_date_min"] = dates[0] if dates else None
            info["income_date_max"] = dates[-1] if dates else None

        if name == "汇总":
            info["summary_preview_values"] = [
                {"row": r["row"], "values": r["value_mode"], "formulas": r["formula_mode"]}
                for r in s["preview_rows"][:20]
            ]

        # convert Counter
        info["formula_patterns"] = dict(info["formula_patterns"])
        result["sheets"][name] = info
    return result


def main():
    details = []
    for p in sorted(OUT.glob("*.json")):
        if p.name in {"summary.json", "details.json"}:
            continue
        if p.suffix != ".json":
            continue
        # skip if script itself somehow
        data = json.loads(p.read_text(encoding="utf-8"))
        if "file_name" not in data:
            continue
        details.append(analyze_one(data))

    # Cross-file comparison of 支出 level1/level2 from column samples
    cross = {
        "expense_level1_by_file": {},
        "expense_level2_by_file": {},
        "income_headers_by_file": {},
        "summary_row4_formulas_by_file": {},
    }
    for item in details:
        exp = item["sheets"].get("支出", {})
        # use column B/C samples more completely from original
        cross["expense_level1_by_file"][item["file"]] = exp.get("columns", {}).get("B", {}).get("samples")
        cross["expense_level2_by_file"][item["file"]] = exp.get("columns", {}).get("C", {}).get("samples")
        inc = item["sheets"].get("收入", {})
        cross["income_headers_by_file"][item["file"]] = inc.get("header_row2")
        summ = item["sheets"].get("汇总", {})
        if summ.get("summary_preview_values"):
            cross["summary_row4_formulas_by_file"][item["file"]] = summ["summary_preview_values"][3]

    payload = {"details": details, "cross": cross}
    (OUT / "details.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print("wrote details.json")

    # Print concise comparison
    for item in details:
        print("=" * 70)
        print(item["file"])
        for sn, sh in item["sheets"].items():
            print(f"  [{sn}] formulas={sh['formula_count']} size={sh['max_row']}x{sh['max_col']}")
            if sn == "支出":
                print("    L1 samples:", sh["columns"]["B"]["samples"])
                print("    L2 samples:", sh["columns"]["C"]["samples"][:15])
                print("    D1 formula:", sh["unique_formulas_sample"][:1])
            if sn == "收入":
                print("    header:", sh.get("header_row2"))
                print("    row1 formulas:", sh.get("row1_formulas"))
                print("    dates:", sh.get("income_date_min"), "->", sh.get("income_date_max"))
            if sn == "汇总":
                row4 = sh["summary_preview_values"][3]
                print("    row4 formulas:", row4["formulas"])
                print("    row4 values:", row4["values"])


if __name__ == "__main__":
    main()
