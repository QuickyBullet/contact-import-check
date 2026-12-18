"""Read-only stock import check with exact SKU identity and conflict review."""
import argparse
import csv
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

CATALOG = ("sku", "product", "current_stock")
INCOMING = ("sku", "new_stock", "expected_stock")


def read_csv(path, header):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, ())) != tuple(header):
            raise ValueError(f"{Path(path).name}: expected {','.join(header)}")
        result = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"{Path(path).name}, line {reader.line_num}: invalid column count")
            result.append(dict(zip(header, row)))
        return result


def sku_ok(value):
    # Don't coerce numbers or silently normalize SKU text.
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value))


def quantity(value):
    if not re.fullmatch(r"0|[1-9][0-9]{0,8}", value):
        return None
    return int(value)


def inspect(catalog, incoming):
    index = {}
    for row in catalog:
        sku = row["sku"]
        if not sku_ok(sku) or sku in index or quantity(row["current_stock"]) is None:
            raise ValueError("Catalog contains invalid or repeated SKU or stock")
        index[sku] = row
    counts = Counter(row["sku"] for row in incoming)
    decisions = []
    for n, row in enumerate(incoming, 1):
        sku = row["sku"]
        actual = quantity(index[sku]["current_stock"]) if sku in index else None
        target = quantity(row["new_stock"])
        expected = quantity(row["expected_stock"]) if row["expected_stock"] else None
        if not sku_ok(sku):
            status, reason = "review", "INVALID_SKU"
        elif sku not in index:
            status, reason = "review", "UNKNOWN_SKU"
        elif counts[sku] > 1:
            status, reason = "review", "REPEATED_SKU"
        elif target is None:
            status, reason = "review", "INVALID_STOCK"
        elif row["expected_stock"] and expected is None:
            status, reason = "review", "INVALID_EXPECTED"
        elif actual == target:
            status, reason = "unchanged", "ALREADY_AT_TARGET"
        elif expected is not None and expected != actual:
            status, reason = "review", "STALE_BASELINE"
        else:
            status, reason = "ready", "SAFE_CANDIDATE"
        decisions.append({"input_row": n, "sku": sku, "current_stock": actual,
                          "new_stock": row["new_stock"], "expected_stock": row["expected_stock"],
                          "status": status, "reason": reason})
    return decisions


def safe_cell(value):
    # Use text protection for untrusted values in spreadsheet-opened reports.
    s = "" if value is None else str(value)
    return "'" + s if s and (s[0] in "=+-@\t\r\n" or s.lstrip()[:1] in ("=", "+", "-", "@")) else s


def render_report(decisions):
    counts = Counter(row["status"] for row in decisions)
    esc = lambda x: html.escape("" if x is None else str(x))
    rows = "".join(
        "<tr>" + "".join(f"<td>{esc(row[k])}</td>" for k in
        ("input_row", "sku", "current_stock", "new_stock", "expected_stock", "status", "reason"))
        + "</tr>" for row in decisions)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Inventory import preflight</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f7f5;color:#18362f;font:16px/1.55 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:36px 20px}}h1{{font-size:clamp(28px,4vw,44px);line-height:1.1;margin:8px 0}}p{{color:#49645b}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:25px 0}}.card{{background:white;border:1px solid #dbe5df;padding:18px;border-radius:12px}}.card b{{font-size:32px;display:block}}table{{border-collapse:collapse;width:100%;background:white}}th,td{{padding:12px;text-align:left;border-bottom:1px solid #e1e7e2;white-space:nowrap}}th{{background:#173c32;color:white}}.scroll{{overflow:auto}}footer{{font-size:13px;color:#49645b}}@media(max-width:600px){{.cards{{gap:6px}}.card{{padding:10px}}.card b{{font-size:25px}}}}
</style><main><h1>Stock update: review before import</h1><p>Every incoming row has a decision. Only ready candidates belong in the proposed update file.</p>
<div class="cards"><div class="card"><b>{counts['ready']}</b>Ready</div><div class="card"><b>{counts['review']}</b>Needs review</div><div class="card"><b>{counts['unchanged']}</b>Already correct</div></div>
<div class="scroll"><table><thead><tr><th>Row</th><th>SKU</th><th>Current</th><th>Requested</th><th>Expected</th><th>Decision</th><th>Reason</th></tr></thead><tbody>{rows}</tbody></table></div><footer><p>No live store or catalog was changed. Review stale and conflicting records before approving an import.</p></footer></main></html>"""


def write_reports(out, decisions):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ready = [r for r in decisions if r["status"] == "ready"]
    with (out / "ready.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("sku", "new_stock"))
        writer.writerows((r["sku"], r["new_stock"]) for r in ready)
    with (out / "decisions.csv").open("w", encoding="utf-8", newline="") as f:
        columns = ("input_row", "sku", "current_stock", "new_stock", "expected_stock", "status", "reason")
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows([safe_cell(r[k]) for k in columns] for r in decisions)
    (out / "decisions.json").write_text(json.dumps(decisions, indent=2), encoding="utf-8")
    (out / "report.html").write_text(render_report(decisions), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("catalog", type=Path)
    ap.add_argument("changes", type=Path)
    ap.add_argument("--out", type=Path, default=Path("output"))
    args = ap.parse_args(argv)
    try:
        # Protect input files: require a fresh output directory.
        if args.out.exists():
            raise ValueError("Choose a new output directory")
        decisions = inspect(read_csv(args.catalog, CATALOG), read_csv(args.changes, INCOMING))
        write_reports(args.out, decisions)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Cannot check import: {exc}", file=sys.stderr)
        return 2
    counts = Counter(r["status"] for r in decisions)
    print(f"{len(decisions)} rows: {counts['ready']} ready, {counts['review']} review, {counts['unchanged']} unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
