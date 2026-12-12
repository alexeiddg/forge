"""Synthetic starting point. The empty-input regression is intentional."""

import csv
import io


def export_csv(records):
    if not records:
        return ""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["id", "name"])
    writer.writerows(records)
    return output.getvalue()
