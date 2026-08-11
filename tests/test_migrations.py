from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_migration_chain_is_linear():
    cfg = Config(Path(__file__).parent.parent / "backend" / "alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert len(heads) == 1, f"Expected single head, got {len(heads)}: {heads}"


def test_migration_revisions_form_single_line():
    cfg = Config(Path(__file__).parent.parent / "backend" / "alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    revisions = list(script.walk_revisions())
    assert len(revisions) >= 1, "No migration revisions found"

    current = None
    for rev in revisions:
        if current is not None:
            assert rev.revision == current, (
                f"Branch detected: revision {rev.revision} expects "
                f"down_revision={rev.down_revision}, "
                f"but next revision expects {current}"
            )
        current = rev.down_revision


def test_all_migrations_have_unique_revisions():
    cfg = Config(Path(__file__).parent.parent / "backend" / "alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    revisions = list(script.walk_revisions())
    rev_ids = [r.revision for r in revisions]
    assert len(rev_ids) == len(set(rev_ids)), "Duplicate revision IDs found"


def test_migration_revision_count():
    cfg = Config(Path(__file__).parent.parent / "backend" / "alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    revisions = list(script.walk_revisions())
    assert len(revisions) == 11, f"Expected 11 migrations, found {len(revisions)}"
