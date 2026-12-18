# Inventory Import Preflight

One stock file says a mug has four units. Another line says nine. Sorting the file should not decide how many your store can sell.

## Compare five files without installing software

[Download inventory.html](https://github.com/QuickyBullet/contact-import-check/raw/refs/heads/main/projects/inventory-import-preflight/inventory.html) · [Inspect source](inventory.html)

Open the downloaded HTML file in a modern browser with JavaScript enabled. Choose **Try 50,000 rows** to build the fictional test locally, or **Small sample** to start over. No installation or login is required.

Use one reference CSV and one to four incoming CSVs. The batch accepts **50,000 data rows and 25 MB combined**, with up to **50 columns per file**. Use comma-separated UTF-8 files. Match the incoming headers and their order across files. File 1 is the reference. File numbers and line numbers in the log point to the original data. For multiline records, the line is the last physical line. Downloads include all incoming files regardless of the displayed filters. Import identifiers as text to preserve leading zeros. Keep files private and check results before importing.

Run `node test_imports.cjs` from the repository root with Node 18+ to reproduce both capacity checks and the error cases.

**Search for `SKU-24500`.** One update asks for 4 units and another asks for 9. Neither enters the proposed changes. The fictional test compares a 25,000-row catalog with four files containing 25,000 requested changes in total.

| Proposed updates | Already correct | Held for review |
| ---: | ---: | ---: |
| 24,000 | 500 | 500 rows for 250 repeated SKUs |

Use a reference with `sku,current_stock` and incoming files containing `sku,new_stock`. Include `expected_stock` to flag stale changes. Match exact SKUs with letters, digits, dots, hyphens or underscores. Start with a letter or digit. Supply nonnegative whole quantities with up to nine digits and no leading zeros. Extra columns appear in the audit, while Ready contains only the SKU and proposed quantity. All repeated SKU requests stay on hold, even if identical.

For a later check, choose a fresh catalog under **Did the counts land?** and select **Compare**. The separate local recheck accepts a single file up to 25 MB and 50,000 rows. Look at the difference before making any edits. An intervening order can change the stock.

## Original two-file Python example

This Python tool checks a store's fictional catalog against a stock-change CSV **before** any update. Exact SKU strings stay intact, repeated product updates are held, and a stale expected stock count is flagged rather than overwritten.

[Browse the full project portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/contact-import-check/actions/workflows/inventory-import-preflight.yml)

## Did the stock update stick?

[Check the two proposed updates against a later export](examples/stock-check.csv). SKU 0074 now shows zero as expected. TEE-L was meant to change from 11 to 13, but the later export shows 12. Check for intervening sales or adjustments before taking action. A difference alone cannot tell you why the count changed.

Run this from the project folder. Keep the original catalog and changes file. Omit `--after` for a before-and-after checklist with pending results. Supply a fresh catalog with the same columns to check the counts. The tool never edits stock. Import SKU columns as text to preserve leading zeros.

```sh
python stock_followup.py examples/catalog.csv examples/changes.csv --after examples/later-catalog.csv --out recount
```

## Try the real sample

Python 3.11+; no third-party dependencies or live store access.

From the repository root, enter the project folder first.

```sh
cd projects/inventory-import-preflight
python preflight.py examples/catalog.csv examples/changes.csv --out output
python -m unittest -v
```

Open [the sample report](examples/report.html) locally or inspect [the decision file](examples/decisions.csv). Eight incoming rows produce two ready candidates, five review rows and one unchanged row. SKUs 0074 and 74 are distinct; zero stock remains valid. Applying the two ready rows to a copy of the catalog and repeating the same check produces no further proposed changes.

Output:
- `ready.csv` — only candidates for review and import; SKU is text and must be imported as text to preserve leading zeros.
- `decisions.csv` and `decisions.json` — reason for every input row. The CSV protects formula-like invalid values; JSON preserves raw values.
- `report.html` — offline summary.

## Scope

Inputs have the exact headers in the sample. Stock is a nonnegative whole-unit count, with optional expected stock for optimistic checking. The script requires a fresh output directory, does not modify inputs and never connects to a store. It does not implement platform-specific import formats, variants, transactions, permissions or live inventory synchronization. Agree on matching rules before using real exports and recheck stock against a current export.

This is an independent demonstration with fictional products.
