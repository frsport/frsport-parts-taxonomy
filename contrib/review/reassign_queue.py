"""Append a catalog-bot reassign row after a missing-term suggestion becomes a new term.

The queue lives at data/reassign-queue.jsonl. Catalog bots read it and retag
products that were parked on the closest existing term. This script does not
write to Shopify or any store catalog.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

QUEUE_REL = Path("data/reassign-queue.jsonl")

PROPOSED = re.compile(r"(?im)^proposed name:\s*(.+)$")
TITLE = re.compile(r"(?im)^product title:\s*(.+)$")
SKU = re.compile(r"(?im)^product sku:\s*(.+)$")
CLOSEST = re.compile(r"(?im)^closest term:\s*(FRS-T-\d{4,})")


def parse_missing_fields(text: str) -> dict:
    def one(pat):
        m = pat.search(text or "")
        return (m.group(1).strip() if m else "")
    return {
        "proposed_name": one(PROPOSED),
        "product_title": one(TITLE),
        "product_sku": one(SKU),
        "closest_term_id": one(CLOSEST),
    }


def append_ready_row(repo: Path, item: dict, change: dict, new_term_id: str | None = None) -> Path | None:
    """Add a ready_to_reassign row when the panel's change is add_term from a missing-term suggestion."""
    text = item.get("text") or ""
    typ = ""
    m = re.search(r"\bproposal:(missing_term|new_term)\b", text)
    fields = parse_missing_fields(text)
    if not fields["product_sku"] and not fields["product_title"]:
        return None
    if not (fields["closest_term_id"] or item.get("term_id")):
        return None
    repo = Path(repo)
    dest = repo / QUEUE_REL
    dest.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "status": "ready_to_reassign",
        "new_term_id": new_term_id or "",
        "new_term_name": change.get("name") or fields["proposed_name"],
        "closest_term_id": fields["closest_term_id"] or item.get("term_id"),
        "proposed_name": fields["proposed_name"] or change.get("name") or "",
        "product_title": fields["product_title"],
        "product_sku": fields["product_sku"],
        "proposal_issue": item.get("number"),
        "source": "missing_term",
    }
    if not row["new_term_id"]:
        # try to read the newly added term id from the working tree
        try:
            terms = json.loads((repo / "data/terms.json").read_text())["terms"]
            want = (row["new_term_name"] or "").strip().casefold()
            for t in reversed(terms):
                if "merged_into" not in t and t["name"].strip().casefold() == want:
                    row["new_term_id"] = t["id"]
                    break
        except Exception:
            pass
    with dest.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return dest
