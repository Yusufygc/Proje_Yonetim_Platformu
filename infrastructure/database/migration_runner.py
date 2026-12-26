"""Minimal idempotent migration runner for the local SQLite database."""
from __future__ import annotations

import logging
import re
from collections.abc import Callable

from sqlalchemy import MetaData, Table, inspect, select, text, update
from sqlalchemy.engine import Engine

from infrastructure.database.base_model import Base

logger = logging.getLogger(__name__)

Migration = Callable[[Engine], None]

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _safe_identifier(name: str) -> str:
    """Tablo/kolon adının alfanümerik+alt çizgi kalıbına uyduğunu doğrular.

    SQLAlchemy DDL tanımlayıcılarını (tablo/kolon adı) parametre olarak
    bağlayamaz — yalnızca değerler bağlanabilir. Bu fonksiyonlar text()
    içine ad gömmeden önce sıkı bir allowlist ile korunur.
    """
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Geçersiz SQL tanımlayıcısı: {name!r}")
    return name

DEFAULT_WORKFLOW_STAGES = [
    ("Fikir", "Fikir ve ihtiyaç netleştirme", 0),
    ("Analiz", "Kapsam, problem ve çözüm analizi", 1),
    ("Tasarım", "Mimari ve UI/UX tasarımı", 2),
    ("Geliştirme", "Kodlama ve implementasyon", 3),
    ("Test", "Test ve kalite güvencesi", 4),
    ("Yayın", "Yayına alma ve paketleme", 5),
    ("Bakım", "İyileştirme ve takip", 6),
    ("Tamamlandı", "Proje kapanışı", 7),
]


def run_migrations(engine: Engine) -> None:
    """Run all known migrations once; every migration is still idempotent."""
    _import_models()
    _ensure_migration_table(engine)
    migrations: list[tuple[str, Migration]] = [
        ("001_create_metadata_tables", _create_metadata_tables),
        ("002_add_mvp_columns", _add_mvp_columns),
        ("003_normalize_enums_and_seed_workflow", _normalize_enums_and_seed_workflow),
        ("004_add_task_hierarchy_columns", _add_task_hierarchy_columns),
        ("005_add_performance_indexes", _add_performance_indexes),
        ("006_add_list_sort_order", _add_list_sort_order),
        ("007_add_memo_sort_order", _add_memo_sort_order),
        ("008_add_task_analytics_indexes", _add_task_analytics_indexes),
    ]
    for migration_id, migration in migrations:
        if _is_applied(engine, migration_id):
            continue
        logger.info("Migration çalışıyor: %s", migration_id)
        migration(engine)
        _mark_applied(engine, migration_id)


def _import_models() -> None:
    import domain.models  # noqa: F401


def _ensure_migration_table(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )


def _is_applied(engine: Engine, migration_id: str) -> bool:
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT 1 FROM schema_migrations WHERE version = :version"),
            {"version": migration_id},
        ).first()
        return result is not None


def _mark_applied(engine: Engine, migration_id: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("INSERT OR IGNORE INTO schema_migrations(version) VALUES (:version)"),
            {"version": migration_id},
        )


def _create_metadata_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)


def _add_mvp_columns(engine: Engine) -> None:
    _create_metadata_tables(engine)
    _add_column(engine, "projects", "health", "VARCHAR(20) NOT NULL DEFAULT 'UNKNOWN'")
    _add_column(engine, "projects", "manual_progress_percent", "INTEGER")
    _add_column(engine, "project_stages", "started_at", "DATETIME")
    _add_column(engine, "project_stages", "acceptance_criteria", "TEXT")
    _add_column(engine, "tasks", "estimated_minutes", "INTEGER")
    _add_column(engine, "tasks", "spent_minutes", "INTEGER")
    _add_column(engine, "tasks", "completed_at", "DATETIME")
    _add_column(engine, "tasks", "blocked_reason", "TEXT")
    _add_column(engine, "checklist_items", "completed_at", "DATETIME")
    _add_column(engine, "decision_records", "superseded_by_decision_id", "INTEGER")


def _normalize_enums_and_seed_workflow(engine: Engine) -> None:
    _update_value(engine, "ideas", "status", "DRAFT", "RAW")
    _update_value(engine, "ideas", "status", "POSTPONED", "DEFERRED")
    _update_value(engine, "project_stages", "status", "PENDING", "NOT_STARTED")
    _update_value(engine, "project_stages", "status", "COMPLETED", "DONE")
    _update_value(engine, "decision_records", "status", "CHANGED", "SUPERSEDED")
    _update_value(engine, "decision_records", "status", "CANCELED", "CANCELLED")
    _seed_workflow_stages(engine)


def _add_task_hierarchy_columns(engine: Engine) -> None:
    _add_column(engine, "tasks", "parent_task_id", "INTEGER")
    _create_index(engine, "idx_tasks_parent_task_id", "tasks", "parent_task_id")


def _add_performance_indexes(engine: Engine) -> None:
    _create_index(engine, "idx_tasks_status", "tasks", "status")
    _create_index(engine, "idx_tasks_priority", "tasks", "priority")
    _create_index(engine, "idx_tasks_task_type", "tasks", "task_type")
    _create_index(engine, "idx_projects_status", "projects", "status")
    _create_index(engine, "idx_projects_is_archived", "projects", "is_archived")
    _create_index(engine, "idx_ideas_status", "ideas", "status")


def _add_list_sort_order(engine: Engine) -> None:
    # notes/ideas ilk kez sıralama kolonu kazanıyor; projects zaten display_order'a
    # sahip ama eski veritabanlarında kolon eksik kalmış olabilir (savunmacı ekleme).
    _add_column(engine, "notes", "sort_order", "INTEGER NOT NULL DEFAULT 0")
    _add_column(engine, "ideas", "sort_order", "INTEGER NOT NULL DEFAULT 0")
    _add_column(engine, "projects", "display_order", "INTEGER NOT NULL DEFAULT 0")
    _backfill_list_sort_order(engine, "notes", "sort_order")
    _backfill_list_sort_order(engine, "ideas", "sort_order")


def _backfill_list_sort_order(
    engine: Engine, table_name: str, column_name: str, order_column: str = "created_at"
) -> None:
    """Mevcut satırlara eski görüntüleme sırasına göre artan bir değer atar.

    Kolon yeni eklendiği için tüm satırlar aynı varsayılanı (0) taşıyor; bu da
    ilk sürükle-bırak öncesi tüm kayıtların aynı sırada görünmesine (ve
    kullanıcının önceden alıştığı görsel sıranın bozulmasına) yol açar.
    `order_column`, migrasyon öncesi repository'nin ORDER BY'ına eşleşmeli
    (ör. memos `updated_at` ile sıralanıyordu, notes/ideas `created_at` ile).
    """
    if not inspect(engine).has_table(table_name):
        return
    table = Table(table_name, MetaData(), autoload_with=engine)
    id_col = table.c["id"]
    order_col = table.c[order_column]
    with engine.begin() as conn:
        rows = conn.execute(select(id_col).order_by(order_col.desc(), id_col.desc())).fetchall()
        for index, row in enumerate(rows):
            conn.execute(update(table).where(id_col == row[0]).values(**{column_name: index}))


def _add_memo_sort_order(engine: Engine) -> None:
    _add_column(engine, "memos", "sort_order", "INTEGER NOT NULL DEFAULT 0")
    _backfill_list_sort_order(engine, "memos", "sort_order", order_column="updated_at")


def _add_task_analytics_indexes(engine: Engine) -> None:
    """Alembic `0008` ile aynı sonucu verir; bu yol head olarak damgalandığı için burada da gerekir."""
    _create_index(engine, "ix_tasks_parent_task_id", "tasks", "parent_task_id")
    _create_index(engine, "ix_tasks_status_completed_at", "tasks", "status", "completed_at")
    _create_index(engine, "ix_tasks_created_at", "tasks", "created_at")
    with engine.begin() as conn:
        conn.execute(text("DROP INDEX IF EXISTS idx_tasks_parent_task_id"))


def _add_column(engine: Engine, table_name: str, column_name: str, column_sql: str) -> None:
    if not inspect(engine).has_table(table_name):
        return
    columns = {col["name"] for col in inspect(engine).get_columns(table_name)}
    if column_name in columns:
        return
    table_name = _safe_identifier(table_name)
    column_name = _safe_identifier(column_name)
    with engine.begin() as conn:
        conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_sql}"))


def _create_index(engine: Engine, index_name: str, table_name: str, *column_names: str) -> None:
    if not inspect(engine).has_table(table_name):
        return
    columns = {col["name"] for col in inspect(engine).get_columns(table_name)}
    if not set(column_names) <= columns:
        return
    index_name = _safe_identifier(index_name)
    table_name = _safe_identifier(table_name)
    column_list = ", ".join(_safe_identifier(name) for name in column_names)
    with engine.begin() as conn:
        conn.execute(text(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}({column_list})"))


def _update_value(engine: Engine, table_name: str, column_name: str, old: str, new: str) -> None:
    if not inspect(engine).has_table(table_name):
        return
    table_name = _safe_identifier(table_name)
    column_name = _safe_identifier(column_name)
    with engine.begin() as conn:
        conn.execute(
            text(f"UPDATE {table_name} SET {column_name} = :new WHERE {column_name} = :old"),
            {"old": old, "new": new},
        )


def _seed_workflow_stages(engine: Engine) -> None:
    if not inspect(engine).has_table("workflow_stages"):
        return
    with engine.begin() as conn:
        existing = conn.execute(text("SELECT COUNT(*) FROM workflow_stages")).scalar_one()
        if existing:
            return
        for name, description, display_order in DEFAULT_WORKFLOW_STAGES:
            conn.execute(
                text(
                    """
                    INSERT INTO workflow_stages(name, description, display_order, is_default)
                    VALUES (:name, :description, :display_order, 1)
                    """
                ),
                {
                    "name": name,
                    "description": description,
                    "display_order": display_order,
                },
            )
