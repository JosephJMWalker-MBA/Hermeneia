"""Seed an isolated workspace with the synthetic book work attached (Phase 1 browser evidence).

Usage (Hermeneia's Python, with the Compositor exports from setup-scratch-env.sh):
    python seed_workspace.py WORKSPACE_DB BOOK_WORK_DIR
BOOK_WORK_DIR is produced by: <compositor-python> hermeneia/authoring/synthetic_work.py DIR --book
All text is synthetic.
"""
import sys
from pathlib import Path

from hermeneia.authoring import service
from hermeneia.authoring.service import CompositorConfig

db, work = Path(sys.argv[1]), Path(sys.argv[2])
db.parent.mkdir(parents=True, exist_ok=True)
print(sorted(service.attach_work(db, work, actor="author", config=CompositorConfig.from_env())))
