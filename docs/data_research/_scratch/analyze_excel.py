# -*- coding: utf-8 -*-
"""Read-only Excel structure extractor. Does not modify source files."""

from pathlib import Path
import json
import hashlib
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

SRC = Path(r"G:\RestaurantBusinessAnalytics\data\source_copy")
OUT = Path(r"G:\RestaurantBusinessAnalytics\docs\data_research\_scratch")
OUT.mkdir(parents=True, exist_ok=True)


def safe_name(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in text)


def serialize(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def analyze_file(path: Path) -> dict:
    wb_f = load_workbook(path, data_only=False, read_only=False)
    wb_v = load_workbook(path, data_only=True, read_only=False)

    file_info = {
        "file_name": path.name,
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "sheet_count": len(wb_f.sheetnames),
        "sheet_names": wb_f.sheetnames,
        "defined_names": [],
        "external_links": [],
        "sheets": [],
    }

    try:
        for dn in wb_f.defined_names.definedName:
            file_info["defined_names"].append(
                {
                    "name": dn.name,
                    "attr_text": dn.attr_text,
                    "hidden": bool(getattr(dn, "hidden", False)),
                }
            )
    except Exception as exc:  # noqa: BLE001
        file_info["defined_names_error"] = str(exc)

    try:
        if getattr(wb_f, "_external_links", None):
            for link in wb_f._external_links:
                file_info["external_links"].append(str(link))
    except Exception as exc:  # noqa: BLE001
        file_info["external_links_error"] = str(exc)

    for sname in wb_f.sheetnames:
        ws = wb_f[sname]
        ws_v = wb_v[sname]

        max_row = ws.max_row or 0
        max_col = ws.max_column or 0
        merged = [str(r) for r in ws.merged_cells.ranges]
        hidden_rows = [idx for idx, dim in ws.row_dimensions.items() if dim.hidden]
        hidden_cols = [
            get_column_letter(idx)
            for idx, dim in ws.column_dimensions.items()
            if dim.hidden
        ]

        validations = []
        dv = getattr(ws, "data_validations", None)
        if dv and getattr(dv, "dataValidation", None):
            for item in dv.dataValidation:
                validations.append(
                    {
                        "type": item.type,
                        "formula1": item.formula1,
                        "formula2": item.formula2,
                        "sqref": str(item.sqref),
                        "allow_blank": item.allow_blank,
                        "showDropDown": item.showDropDown,
                    }
                )

        formulas = []
        preview_rows = []
        preview_limit = min(max_row, 100)

        for r in range(1, preview_limit + 1):
            row_f = []
            row_v = []
            for c in range(1, max_col + 1):
                cell = ws.cell(r, c)
                cell_v = ws_v.cell(r, c)
                vf = cell.value
                vv = cell_v.value
                row_f.append(serialize(vf))
                row_v.append(serialize(vv))
                is_formula = isinstance(vf, str) and vf.startswith("=")
                if is_formula:
                    formulas.append(
                        {
                            "addr": f"{get_column_letter(c)}{r}",
                            "row": r,
                            "col": c,
                            "col_letter": get_column_letter(c),
                            "formula": vf,
                            "cached_value": serialize(vv),
                            "number_format": cell.number_format,
                            "data_type": cell.data_type,
                        }
                    )
            preview_rows.append(
                {"row": r, "formula_mode": row_f, "value_mode": row_v}
            )

        if max_row > preview_limit:
            for r in range(preview_limit + 1, max_row + 1):
                for c in range(1, max_col + 1):
                    cell = ws.cell(r, c)
                    vf = cell.value
                    if isinstance(vf, str) and vf.startswith("="):
                        cell_v = ws_v.cell(r, c)
                        formulas.append(
                            {
                                "addr": f"{get_column_letter(c)}{r}",
                                "row": r,
                                "col": c,
                                "col_letter": get_column_letter(c),
                                "formula": vf,
                                "cached_value": serialize(cell_v.value),
                                "number_format": cell.number_format,
                                "data_type": cell.data_type,
                            }
                        )

        columns = []
        for c in range(1, max_col + 1):
            vals = []
            formula_count = 0
            formats = set()
            for r in range(1, max_row + 1):
                cell = ws.cell(r, c)
                cell_v = ws_v.cell(r, c)
                vf = cell.value
                vv = cell_v.value
                if cell.number_format and cell.number_format != "General":
                    formats.add(cell.number_format)
                if isinstance(vf, str) and vf.startswith("="):
                    formula_count += 1
                chosen = vv if vv is not None and str(vv).strip() != "" else None
                if chosen is None and vf is not None and not (
                    isinstance(vf, str) and vf.startswith("=")
                ):
                    chosen = vf
                if chosen is not None and str(chosen).strip() != "":
                    vals.append(chosen)

            samples = []
            seen = set()
            for v in vals:
                key = repr(v)
                if key not in seen:
                    seen.add(key)
                    samples.append(serialize(v))
                if len(samples) >= 15:
                    break

            types = sorted({type(v).__name__ for v in vals[:50]})
            columns.append(
                {
                    "col": c,
                    "letter": get_column_letter(c),
                    "non_empty_count": len(vals),
                    "formula_cell_count": formula_count,
                    "sample_values": samples,
                    "value_types": types,
                    "number_formats": sorted(formats),
                    "header_candidates": {
                        f"row{i}": serialize(ws.cell(i, c).value)
                        for i in range(1, 8)
                    },
                }
            )

        # blank row detection in first 60 rows
        blank_rows = []
        for r in range(1, min(max_row, 60) + 1):
            if all(ws.cell(r, c).value is None for c in range(1, max_col + 1)):
                blank_rows.append(r)

        sheet_info = {
            "name": sname,
            "state": getattr(ws, "sheet_state", "visible"),
            "dimensions": ws.dimensions,
            "max_row": max_row,
            "max_column": max_col,
            "merged_cells": merged,
            "hidden_rows": hidden_rows,
            "hidden_cols": hidden_cols,
            "blank_rows_in_first_60": blank_rows,
            "freeze_panes": str(ws.freeze_panes) if ws.freeze_panes else None,
            "auto_filter": str(ws.auto_filter.ref)
            if ws.auto_filter and ws.auto_filter.ref
            else None,
            "print_area": ws.print_area,
            "data_validations": validations,
            "formula_count": len(formulas),
            "formulas": formulas,
            "columns": columns,
            "preview_rows": preview_rows,
        }
        file_info["sheets"].append(sheet_info)

    wb_f.close()
    wb_v.close()
    return file_info


def main():
    files = sorted(
        p
        for p in SRC.iterdir()
        if p.suffix.lower() in {".xlsx", ".xlsm", ".xls"}
    )
    print(f"FILES={len(files)}")
    summary = []
    for path in files:
        info = analyze_file(path)
        out_path = OUT / f"{safe_name(path.stem)}.json"
        out_path.write_text(
            json.dumps(info, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        item = {
            "file_name": path.name,
            "size_bytes": info["size_bytes"],
            "sha256": info["sha256"],
            "sheet_count": info["sheet_count"],
            "sheet_names": info["sheet_names"],
            "json": str(out_path),
            "total_formulas": sum(s["formula_count"] for s in info["sheets"]),
        }
        summary.append(item)
        print(
            f"OK {path.name} sheets={info['sheet_count']} "
            f"formulas={item['total_formulas']}"
        )

    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("DONE")


if __name__ == "__main__":
    main()
