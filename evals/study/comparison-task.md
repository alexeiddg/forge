# Release comparison tool loses evidence

The comparison can show an unblocked result if one previously passing repetition fails and another improves in the same case. Also, an entire expensive pair can disappear silently if both sides are missing from the CSV.

Preserve the existing Python API and CLI. Make any paired loss block quality, even with compensating wins. Provide optional compare(stream, expected=None) where expected is a text stream with CSV header case,repeat listing exactly the planned pairs. Support the same via --plan PATH. Reject empty, duplicate, malformed, missing and extra slots. Treat labels as opaque and preserve leading zeros and quoted punctuation. Reject blank or outer-whitespace labels consistently in both inputs. Validate the plan in either direction even if files are shuffled. If omitted, remain compatible with valid unplanned runs. Use strict CSV. CLI errors must be nonzero with no successful report. Percentages and totals must continue counting failed spend. No new packages.

Change compare.py and extend test_compare.py. Prove regressions against the old tool and run the full comparator tests. Keep this a reviewable patch. Scope is an offline reporting tool. No network, installs or Git operations.
