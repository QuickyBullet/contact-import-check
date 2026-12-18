"""Compare proposed SKU changes with a later catalog without writing to a store."""
import argparse
import csv
from pathlib import Path
from preflight import CATALOG, INCOMING, inspect, read_csv, write_reports


def followup(decisions, after=None):
    if after is not None:
        inspect(after, [])  # Validate the new catalog, including unique SKU keys.
    latest = {r['sku']: int(r['current_stock']) for r in (after or [])}
    for row in decisions:
        if row['status'] != 'ready':
            continue
        sku, before, target = row['sku'], row['current_stock'], int(row['new_stock'])
        current = latest.get(sku)
        if after is None:
            flag = 'PENDING'
        elif current is None:
            flag = 'MISSING'
        elif current == target:
            flag = 'MATCH'
        else:
            flag = 'CHECK'
        yield (sku, before, target, target - before, current, flag)


def generate(catalog, changes, out, after=None):
    decisions = inspect(read_csv(catalog, CATALOG), read_csv(changes, INCOMING))
    checks = list(followup(decisions, read_csv(after, CATALOG) if after is not None else None))
    out.mkdir(parents=True, exist_ok=False)
    write_reports(out, decisions)
    with (out / 'stock-check.csv').open('x', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(('sku', 'before', 'proposed', 'change', 'later_count', 'result'))
        w.writerows(checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('changes', type=Path)
    parser.add_argument('--after', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        generate(args.catalog, args.changes, args.out, args.after)
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
