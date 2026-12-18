# Before you import a contact list

Sam and Jamie share an office inbox. If you remove duplicates by email alone, one of them disappears. This check sets both aside so you can decide what to keep.

**[All eight automation projects](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md)** · [Inventory Import Preflight](projects/inventory-import-preflight) · [Lead Form Receipt Check](projects/lead-form-receipt-check)

![Contact list cleanup with four proposed additions, three matches and five rows for review](docs/overview.png)

See [the five rows worth checking](preview/review.csv) right on GitHub. For the interactive version, choose **Code → Download ZIP**, extract it and open `preview/report.html` in a recent browser. Select **Review** to see the shared inbox. The report works offline with fictional contacts. No account or installation is needed to view it.

| Incoming | Proposed additions | Matched or repeated | Needs review |
| ---: | ---: | ---: | ---: |
| 12 | 4 | 3 | 5 |

The [proposed additions](preview/ready.csv) exclude all ambiguous rows. [Review items](preview/review.csv) contain the reason for each hold. The [complete log](preview/decisions.csv) accounts for every incoming ID, including skipped records. Original files are read only.

## What this means for your next CRM import

Before committing a spreadsheet to a CRM, review what would be added, what is already present, and what needs a human decision. This demo produces that dry-run evidence without touching the source files or any live CRM.

**Verified locally:** all 10 tests passed on Python 3.13, including a repeated import, ambiguous shared inboxes, conflicting identities and parity with the checked-in report.

## Three checks to try

- **One shared inbox.** S03 and S07 have different names. Both stay on hold. Row order does not break the tie.
- **A changed company.** S08 matches the email of C002 but disagrees with its company. The current entry stays unchanged.
- **A repeated import.** After adding the four proposed rows to a copy of the current list, the same input produces zero further additions. The five open questions remain open.

## Reproduce the example

Python 3.11 or newer, standard library only. From this directory run the following commands. Use a new output directory on each run.

```text
python -m unittest -v
python check.py --out second-run
```

For a different pair of fictional files use `python check.py --current old.csv --incoming new.csv --out another-run`. Input must be a comma-separated UTF-8 file with columns `id,name,email,company` in that order. Use an independent, unique source row ID in each file. A row ID is a trace reference and should not overwrite an existing CRM identifier.

## What the rules assume

The sample ignores email case and surrounding spaces. It keeps plus tags and dots. Names and companies are compared without case or repeated whitespace. A name alone cannot trigger a merge. Matching incoming copies keep the lowest source ID in text order. Missing or unsupported addresses, conflicting details and multiple existing records for the same address require review. The checker also holds records when a matching name and company have different addresses.

This is a four-field preview. It does not verify who owns an email, test delivery, resolve fuzzy matches, preserve additional fields, or write to a CRM. Some valid email formats fall outside this conservative screen. Unexpected columns, duplicate IDs, control characters and formula-like leading characters stop the run. Check the matching policy before adapting it. Reports and CSVs contain the supplied values. Keep exports private.

Matthew P. · Independent demonstration with fictional records.
