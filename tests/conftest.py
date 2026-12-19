"""Record the user-story marks of every collected test (used for the traceability matrix)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pytest_collection_modifyitems(session, config, items):
    out = {}
    for it in items:
        name = f"{Path(it.fspath).relative_to(ROOT).as_posix()}::{it.originalname}"
        for m in it.iter_markers("story"):
            out.setdefault(m.args[0], set()).add(name)
    d = ROOT / "qa-results"
    d.mkdir(exist_ok=True)
    (d / "story_map.json").write_text(json.dumps({k: sorted(v) for k, v in sorted(out.items())}, indent=2), encoding="utf-8")
