"""Edit each content class of the synthetic validation manuscript once; report outcomes.

Usage (Hermeneia's Python, Compositor exports set): python edit_matrix.py WORKSPACE_DB
Writes to WORKSPACE_DB: every edit is proposed and, if valid, approved. All text is synthetic.
"""
import json
import sys

from hermeneia.authoring import service
from hermeneia.authoring.service import AuthoringError, CompositorConfig

db = sys.argv[1]
config = CompositorConfig.from_env()
EDITS = [  # (role, occurrence, old substring, new substring, label)
    ("title", 0, "Tidewater", "Tidewater and Estuary", "title page title"),
    ("author", 0, "synthetic surveyor", "synthetic cartographer", "author line"),
    ("front_matter", 0, "2026", "2026–2027", "copyright line, en dash"),
    ("chapter_title", 0, "Salt", "Brine", "chapter title (contents target)"),
    ("section_heading", 0, "Soundings", "Depth soundings", "section heading"),
    ("block_quote", 0, "flood", "spring flood", "block quotation"),
    ("list", 1, "old ferry slip", "old ferry slip — north side", "list item"),
    ("footnote", 0, "low water", "low water, 1932", "footnote"),
    ("body", 0, "naïve", "naïveté", "body, precomposed accents"),
    ("body", 1, "étude", "études", "body, combining accents kept decomposed"),
    ("body", 2, "דוד", "דוד בן ישי", "body, right-to-left words"),
    ("body", 3, "潮汐", "潮汐表", "body, CJK"),
]
rows = []
for role, occurrence, old, new, label in EDITS:
    state = service.projection(db, config=config)
    units = [u for u in state["units"] if u["semantic_role"] == role]
    unit = units[occurrence]
    assert old in unit["text"], (label, unit["text"])
    text = unit["text"].replace(old, new, 1)
    row = {"label": label, "role": role}
    try:
        proposal = service.propose(db, unit_id=unit["id"], parent_version_ref=state["current_version_ref"],
                                   new_text=text, rationale=f"Validation edit: {label}.", actor="author", config=config)
    except AuthoringError as exc:
        row.update(stage="propose-error", codes=[exc.code]); rows.append(row); continue
    row["proposal"] = proposal["validation_status"]
    row["proposal_codes"] = [f["code"] for f in proposal["findings"]]
    if proposal["validation_status"] == "valid":
        result = service.decide(db, proposal_id=proposal["id"], decision="approved", rationale="Validation approval.",
                                actor="author", config=config)
        outcome = result["outcome"]
        row["outcome"] = outcome["status"]
        row["outcome_codes"] = [f["code"] for f in json.loads(outcome["findings_json"])]
        row["proof"] = (outcome.get("proof") or {}).get("status")
        after = service.projection(db, config=config)
        row["head"] = after["current_version_label"]
        row["text_now"] = next(u["text"] for u in after["units"] if u["id"] == unit["id"] or unit["id"] in [l["unit_id"] for l in u["lineage"]]) if outcome["status"] == "accepted" else None
        row["text_ok"] = (row["text_now"] == text) if row["text_now"] is not None else None
    rows.append(row)
for row in rows:
    print(json.dumps(row, ensure_ascii=False))
