"""Add matching preferences, notification metadata and pickup tracking."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_matching_notifications_tracking"
down_revision = "0002_donation_workflow"
branch_labels = None
depends_on = None


def _columns(bind, table):
    return {column["name"]: column for column in inspect(bind).get_columns(table)}


def _add(bind, table, column):
    if column.name not in _columns(bind, table):
        op.add_column(table, column)


def upgrade():
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())

    if "donor_profiles" in tables:
        _add(bind, "donor_profiles", sa.Column("latitude", sa.Float(), nullable=True))
        _add(bind, "donor_profiles", sa.Column("longitude", sa.Float(), nullable=True))
    if "ngo_profiles" in tables:
        for column in (
            sa.Column("latitude", sa.Float(), nullable=True),
            sa.Column("longitude", sa.Float(), nullable=True),
            sa.Column("required_categories", sa.Text(), nullable=False, server_default=""),
            sa.Column("dietary_requirements", sa.String(24), nullable=False, server_default="any"),
            sa.Column("quantity_requirement", sa.Numeric(12, 3), nullable=False, server_default="0"),
            sa.Column("pickup_window_hours", sa.Integer(), nullable=False, server_default="24"),
        ):
            _add(bind, "ngo_profiles", column)
    if "pickup_deliveries" in tables:
        bool_default = sa.text("false") if bind.dialect.name == "postgresql" else sa.text("0")
        for column in (
            sa.Column("pickup_address", sa.String(300), nullable=False, server_default=""),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("delivery_initiated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("quantity_collected", sa.Numeric(12, 3), nullable=True),
            sa.Column("quantity_delivered", sa.Numeric(12, 3), nullable=True),
            sa.Column("pickup_confirmed", sa.Boolean(), nullable=False, server_default=bool_default),
            sa.Column("recipient_confirmed", sa.Boolean(), nullable=False, server_default=bool_default),
            sa.Column("delivery_confirmation", sa.String(255), nullable=False, server_default=""),
            sa.Column("contact_name", sa.String(120), nullable=False, server_default=""),
            sa.Column("contact_phone", sa.String(40), nullable=False, server_default=""),
        ):
            _add(bind, "pickup_deliveries", column)
    if "notifications" in tables:
        _add(bind, "notifications", sa.Column("category", sa.String(40), nullable=False, server_default="general"))
        _add(bind, "notifications", sa.Column("dedup_key", sa.String(160), nullable=True))
        indexes = {index["name"] for index in inspect(bind).get_indexes("notifications")}
        if "ix_notifications_category" not in indexes:
            op.create_index("ix_notifications_category", "notifications", ["category"])
        if "ix_notifications_dedup_key" not in indexes:
            op.create_index("ix_notifications_dedup_key", "notifications", ["dedup_key"])


def downgrade():
    raise RuntimeError("This migration is intentionally forward-only.")
