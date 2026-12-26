"""Analitik sorguları için görev indeksleri ekle, yinelenen üst görev indeksini kaldır.

`idx_tasks_parent_task_id`, `ix_tasks_parent_task_id` ile birebir aynıdır. Kolonu sonradan
eklenmiş eski veritabanlarında yalnızca eski adlı indeks bulunabildiği için önce `ix_` oluşturulur.

Revision ID: 0008_add_task_analytics_indexes
Revises: 0007_add_memo_sort_order
Create Date: 2026-12-27
"""
from __future__ import annotations

from alembic import op

revision = "0008_add_task_analytics_indexes"
down_revision = "0007_add_memo_sort_order"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_tasks_parent_task_id ON tasks (parent_task_id)")
    op.execute("DROP INDEX IF EXISTS idx_tasks_parent_task_id")
    op.execute("CREATE INDEX IF NOT EXISTS ix_tasks_status_completed_at ON tasks (status, completed_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_tasks_created_at ON tasks (created_at)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_tasks_created_at")
    op.execute("DROP INDEX IF EXISTS ix_tasks_status_completed_at")
    op.execute("CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks (parent_task_id)")
