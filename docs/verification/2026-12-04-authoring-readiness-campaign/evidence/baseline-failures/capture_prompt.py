"""Read-only: capture the current legacy Architect prompt for the r251 golden fixture.

Run from the repository root: python capture_prompt.py OUT.txt, then diff OUT.txt with
tests/fixtures/r251/legacy_architect_prompt_golden.txt. Uses a temporary workspace only.
"""
import sys, pathlib
from unittest import mock
sys.path.insert(0, "tests")
import r251_fixtures as fixtures
from test_r251_proposal_mode import FakeArchitect
out = pathlib.Path(sys.argv[1])
import tempfile
d = pathlib.Path(tempfile.mkdtemp())
_db, app = fixtures.golden_workspace(d, "legacy")
provider = FakeArchitect({"title": "T", "thesis": "Th", "sections": [{"claim": "C", "obs_refs": ["OBS-1"], "interp_refs": []}]})
with mock.patch("hermeneia.narrative.artist_providers.get_provider", return_value=provider):
    r = app.test_client().post("/api/architect/generate", json={"directive": fixtures.GOLDEN_DIRECTIVE, "provider": "fake"})
print(r.status_code)
out.write_text(provider.prompts[0])
