"""Write a copy of the snapshot database with no real company names in it.

Run after extract_from_postgres.py and fixup_extracted_db.py, before any upload:

    python scripts/relabel_snapshot.py <source.db> <public.db>

The public download must not put a real company's name beside Cinderhaven data
(owner, 2026-12-18). Retailer and distributor labels come from
reference/retailer_display_labels.json. Auditors and carriers get role labels.
Only names, IDs and column headings change; no number does. The script fails if
any table holds an auditor, carrier or retailer it has no label for.
"""
import json
import sqlite3
import sys
from pathlib import Path

LABELS = Path(__file__).resolve().parent.parent / "reference" / "retailer_display_labels.json"

# partner key in the labels file -> (public ID suffix, real column suffix, public column suffix)
PARTNERS = {
    "RET-WALMART": ("MASS", "walmart", "mass"),
    "RET-COSTCO": ("CLUB", "costco", "club"),
    "RET-WHOLEFOODS": ("NATURAL", "whole_foods", "natural"),
    "RET-KROGER": ("CONVENTIONAL", "kroger", "conventional"),
    "RET-SPROUTS": ("REGNATURAL", "sprouts", "regnatural"),
    "DIST-UNFI": (None, "unfi", "distributor_a"),
    "DIST-KEHE": (None, "kehe", "distributor_b"),
}
CARRIERS = {
    "FedEx": "Parcel carrier A",
    "UPS": "Parcel carrier B",
    "USPS": "Parcel carrier C",
    "R+L Carriers": "LTL carrier A",
    "LTL Freight": "LTL Freight",
}


def cap(label: str) -> str:
    return label[:1].upper() + label[1:]


def relabel(src: Path, dst: Path) -> None:
    if dst.exists():
        sys.exit(f"{dst} already exists")
    data = json.loads(LABELS.read_text(encoding="utf-8"))
    partners = {**data["retailers"], **data["distributors"]}
    work = dst.with_suffix(".tmp")
    work.unlink(missing_ok=True)
    source = sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True)
    conn = sqlite3.connect(work)
    source.backup(conn)
    source.close()

    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    cols = {t: [r[1] for r in conn.execute(f'PRAGMA table_info("{t}")')] for t in tables}

    # Descriptions read "slotting - RET-X"; write the label, as the workbook shows it.
    for key, entry in partners.items():
        conn.execute("UPDATE deductions SET remittance_description = "
                     "replace(remittance_description, ?, ?)", (f" - {key}", f" - {entry['label']}"))

    for key, (new_id, old_col, new_col) in PARTNERS.items():
        entry = partners[key]
        for t in tables:
            for c in cols[t]:
                if c in ("retailer", "chain_name") or (t == "retailers" and c == "name"):
                    conn.execute(f'UPDATE "{t}" SET "{c}" = ? WHERE "{c}" = ?',
                                 (cap(entry["label"]), entry["name"]))
                elif c == "retailer_id" and new_id:
                    conn.execute(f'UPDATE "{t}" SET "{c}" = ? WHERE "{c}" = ?', (f"RET-{new_id}", key))
                elif c == "store_id" and new_id:
                    conn.execute(f'UPDATE "{t}" SET "{c}" = replace("{c}", ?, ?) WHERE "{c}" LIKE ?',
                                 (f"{key}-", f"RET-{new_id}-", f"{key}-%"))
        for c in cols["sku_costs"]:
            if c in (f"wholesale_{old_col}", f"trade_spend_pct_{old_col}"):
                conn.execute(f'ALTER TABLE sku_costs RENAME COLUMN "{c}" TO "{c.replace(old_col, new_col)}"')

    conn.execute("UPDATE retailers SET dispute_portal_name = 'Supplier portal' WHERE dispute_portal_name IS NOT NULL")
    conn.execute("UPDATE retailers SET dispute_portal_url = NULL")

    auditors = [r[0] for r in conn.execute("SELECT DISTINCT auditor_name FROM post_audit_claims ORDER BY 1")]
    for i, name in enumerate(auditors):
        conn.execute("UPDATE post_audit_claims SET auditor_name = ? WHERE auditor_name = ?",
                     (f"Recovery auditor {chr(65 + i)}", name))
    for (name,) in conn.execute("SELECT DISTINCT carrier FROM shipments").fetchall():
        conn.execute("UPDATE shipments SET carrier = ? WHERE carrier = ?", (CARRIERS[name], name))

    allowed = {"Regional Group"} | {cap(partners[k]["label"]) for k in PARTNERS}
    found = {r[0] for r in conn.execute("SELECT name FROM retailers UNION SELECT chain_name FROM stores")}
    if found - allowed:
        sys.exit(f"no label for: {sorted(found - allowed)}")

    conn.commit()
    conn.execute("ANALYZE")
    conn.commit()
    conn.execute("VACUUM INTO ?", (str(dst),))  # leaves no old text in free pages
    conn.close()
    work.unlink()
    print(f"wrote {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    relabel(Path(sys.argv[1]), Path(sys.argv[2]))
