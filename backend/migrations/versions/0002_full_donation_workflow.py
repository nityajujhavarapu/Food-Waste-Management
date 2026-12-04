"""Extend donations with reservation, food safety and request workflow fields."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_donation_workflow"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _column_map(bind, table_name):
    return {column["name"]: column for column in inspect(bind).get_columns(table_name)}


def _add_column(bind, table_name, column):
    if column.name not in _column_map(bind, table_name):
        op.add_column(table_name, column)
        return True
    return False


def _use_string_status(bind, table_name):
    column = _column_map(bind, table_name).get("status")
    if column and bind.dialect.name == "postgresql" and column["type"].__class__.__name__.lower() == "enum":
        op.alter_column(table_name, "status", existing_type=column["type"], server_default=None)
        op.alter_column(
            table_name,
            "status",
            existing_type=column["type"],
            type_=sa.String(24),
            postgresql_using="status::text",
        )


def upgrade():
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "food_donations" in tables:
        _use_string_status(bind, "food_donations")
        added_available_quantity = _add_column(
            bind,
            "food_donations",
            sa.Column("available_quantity", sa.Numeric(12, 3), nullable=False, server_default="0"),
        )
        for column in (
            sa.Column("quantity_unit", sa.String(24), nullable=False, server_default="kg"),
            sa.Column("prepared_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("storage_requirements", sa.Text(), nullable=False, server_default=""),
            sa.Column("additional_instructions", sa.Text(), nullable=False, server_default=""),
            sa.Column("dietary_type", sa.String(24), nullable=False, server_default="vegetarian"),
            sa.Column("image_url", sa.String(500), nullable=True),
        ):
            _add_column(bind, "food_donations", column)
        if added_available_quantity:
            op.execute("UPDATE food_donations SET available_quantity = quantity_kg")
        op.execute(
            "UPDATE food_donations SET status = CASE status "
            "WHEN 'confirmed' THEN 'accepted' WHEN 'completed' THEN 'delivered' ELSE status END"
        )

    if "donation_requests" in tables:
        _use_string_status(bind, "donation_requests")
        added_requested_quantity = _add_column(
            bind,
            "donation_requests",
            sa.Column("requested_quantity", sa.Numeric(12, 3), nullable=False, server_default="0"),
        )
        for column in (
            sa.Column("meals_required", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("pickup_preference", sa.String(300), nullable=False, server_default=""),
            sa.Column("preferred_pickup_at", sa.DateTime(timezone=True), nullable=True),
        ):
            _add_column(bind, "donation_requests", column)
        if added_requested_quantity:
            op.execute("UPDATE donation_requests SET requested_quantity = 0")
        op.execute(
            "UPDATE donation_requests SET status = CASE status "
            "WHEN 'approved' THEN 'accepted' WHEN 'fulfilled' THEN 'delivered' ELSE status END"
        )

    if "users" in tables:
        column = _column_map(bind, "users").get("role")
        if column and bind.dialect.name == "postgresql" and column["type"].__class__.__name__.lower() == "enum":
            op.alter_column("users", "role", existing_type=column["type"], server_default=None)
            op.alter_column(
                "users",
                "role",
                existing_type=column["type"],
                type_=sa.String(24),
                postgresql_using="role::text",
            )

    current_indexes = {
        index["name"] for index in inspect(bind).get_indexes("food_donations")
    } if "food_donations" in tables else set()
    if "ix_food_donations_best_before" not in current_indexes:
        op.create_index("ix_food_donations_best_before", "food_donations", ["best_before"])


def downgrade():
    raise RuntimeError(
        "This migration is intentionally forward-only to preserve existing donation and request data."
    )