"""initial schema

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "contexts",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("organization", sa.String()),
        sa.Column("user_name", sa.String()),
        sa.Column("designation", sa.String()),
        sa.Column("sender_email", sa.String()),
        sa.Column("signature", sa.Text()),
        sa.Column("formality_pref", sa.String()),
        sa.Column("default_tone", sa.String()),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_table(
        "contacts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("context_id", sa.String(), sa.ForeignKey("contexts.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String()),
        sa.Column("designation", sa.String()),
        sa.Column("notes", sa.Text()),
    )
    op.create_index("ix_contacts_context_id", "contacts", ["context_id"])
    op.create_table(
        "relationships",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("context_id", sa.String(), sa.ForeignKey("contexts.id"), nullable=False),
        sa.Column("contact_name", sa.String(), nullable=False),
        sa.Column("role_or_relationship", sa.String(), nullable=False),
        sa.Column("formality_level", sa.String()),
        sa.Column("notes", sa.Text()),
    )
    op.create_index("ix_relationships_context_id", "relationships", ["context_id"])
    op.create_table(
        "emails",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("context_id", sa.String(), sa.ForeignKey("contexts.id"), nullable=False),
        sa.Column("sender", sa.String(), nullable=False),
        sa.Column("recipient", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.String(), nullable=False),
        sa.Column("intent", sa.String()),
        sa.Column("entities_json", sa.Text()),
        sa.Column("thread_id", sa.String()),
    )
    op.create_index("ix_emails_context_id", "emails", ["context_id"])
    op.create_table(
        "templates",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("scenario", sa.String(), nullable=False),
        sa.Column("intent", sa.String(), nullable=False),
        sa.Column("required_slots", sa.Text()),
        sa.Column("optional_slots", sa.Text()),
        sa.Column("supported_tones", sa.Text()),
        sa.Column("context_compatibility", sa.Text()),
        sa.Column("structure", sa.Text(), nullable=False),
    )
    op.create_table(
        "composition_history",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("context_id", sa.String(), nullable=False),
        sa.Column("command", sa.Text(), nullable=False),
        sa.Column("recipient", sa.String(), nullable=False),
        sa.Column("intent", sa.String(), nullable=False),
        sa.Column("selected_template_id", sa.String()),
        sa.Column("selected_template_name", sa.String()),
        sa.Column("factual_core_json", sa.Text()),
        sa.Column("drafts_json", sa.Text()),
        sa.Column("verification_json", sa.Text()),
        sa.Column("evidence_json", sa.Text()),
        sa.Column("generation_json", sa.Text()),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_index("ix_composition_history_context_id", "composition_history", ["context_id"])
    op.create_index("ix_composition_history_created_at", "composition_history", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_composition_history_created_at", table_name="composition_history")
    op.drop_index("ix_composition_history_context_id", table_name="composition_history")
    op.drop_table("composition_history")
    op.drop_table("templates")
    op.drop_index("ix_emails_context_id", table_name="emails")
    op.drop_table("emails")
    op.drop_index("ix_relationships_context_id", table_name="relationships")
    op.drop_table("relationships")
    op.drop_index("ix_contacts_context_id", table_name="contacts")
    op.drop_table("contacts")
    op.drop_table("contexts")
