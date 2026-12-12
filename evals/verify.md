# CSV export · example project recipe

For a disposable copy of `evals/export`, the working directory is the copy's root. Requires Python 3.9+. The M1 acceptance criteria are in `master-plan.md`. The only boundary here is `exporter.export_csv`. No spreadsheet UI or download service is present.

“Blank spreadsheet” suggests at least two possibilities here. Check whether the input contained any records and what the first line actually contained. If no evidence distinguishes the cases, ask for that distinction before editing.

| User wording and input | Existing test target | Expected observable effect |
| --- | --- | --- |
| Missing column names after filtering to zero records | `test_exporter.ExportTests.test_empty_export_preserves_header` | Exactly `id,name\n` |
| Header but no data for one record | `test_exporter.ExportTests.test_header_only_is_not_enough` | Header followed by the original record |
| Commas split names or quotes disappear | `test_exporter.ExportTests.test_quoted_names_and_original_order` | Escape quoted fields and keep row order |

Run `python3 -B -m unittest -v test_exporter`. For one route replace `test_exporter` with the full target above. Each process starts clean, uses in-memory inputs and leaves no files. Inspect the named assertions and exit status. Preserve only a sanitized summary.

On the original M1 fixture from `1f3619c`, the recipe was exercised. The empty case failed with an empty string and the other two passed. No latency or integration claim follows. Refresh that observation against the current copy before relying on it.
