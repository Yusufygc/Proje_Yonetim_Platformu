"""0008: görev analitiği indeksleri hem Alembic hem eski migration yolunda kurulmalı."""
from __future__ import annotations

from pathlib import Path

from alembic import command
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from infrastructure.database import alembic_runner
from infrastructure.database.migration_runner import run_migrations

_NEW_INDEXES = {"ix_tasks_status_completed_at", "ix_tasks_created_at", "ix_tasks_parent_task_id"}
_DUPLICATE = "idx_tasks_parent_task_id"


def _task_indexes(engine: Engine) -> set[str]:
    return {str(index["name"]) for index in inspect(engine).get_indexes("tasks")}


def _upgraded(tmp_path: Path) -> tuple[Engine, str]:
    url = f"sqlite:///{tmp_path / 'migrate.db'}"
    engine = create_engine(url)
    alembic_runner.run_alembic_migrations(engine, url)
    # Yükseltme öncesi açılan bağlantı eski şemayı önbellekte tutar (PRAGMA yeniden okumaz).
    engine.dispose()
    return engine, url


def test_upgrade_when_database_is_new_should_add_indexes_and_drop_duplicate(tmp_path: Path) -> None:
    engine, _url = _upgraded(tmp_path)

    indexes = _task_indexes(engine)

    assert _NEW_INDEXES <= indexes
    assert _DUPLICATE not in indexes


def test_downgrade_when_applied_should_restore_previous_indexes(tmp_path: Path) -> None:
    engine, url = _upgraded(tmp_path)

    command.downgrade(alembic_runner._build_alembic_config(url), "0007_add_memo_sort_order")
    engine.dispose()

    indexes = _task_indexes(engine)
    assert _DUPLICATE in indexes
    assert not {"ix_tasks_status_completed_at", "ix_tasks_created_at"} & indexes


def test_legacy_runner_when_parent_index_only_has_old_name_should_keep_parent_indexed(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    run_migrations(engine)
    with engine.begin() as conn:
        conn.execute(text("DROP INDEX ix_tasks_parent_task_id"))
        conn.execute(text("DELETE FROM schema_migrations WHERE version LIKE '008%'"))

    run_migrations(engine)

    indexes = _task_indexes(engine)
    assert _NEW_INDEXES <= indexes
    assert _DUPLICATE not in indexes
