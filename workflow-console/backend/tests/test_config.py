from pathlib import Path

import pytest

from app.config import Settings


def test_resolve_workdir_accepts_a_child(tmp_path: Path) -> None:
    child = tmp_path / "repo"
    child.mkdir()
    settings = Settings("codex", child, (tmp_path,), ("http://localhost:5173",))

    assert settings.resolve_workdir(str(child)) == child.resolve()


def test_resolve_workdir_rejects_path_outside_allowed_roots(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    settings = Settings("codex", allowed, (allowed,), ("http://localhost:5173",))

    with pytest.raises(ValueError, match="不在允许范围"):
        settings.resolve_workdir(str(outside))
