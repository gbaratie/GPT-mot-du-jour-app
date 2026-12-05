"""Allow concise organization methods without changing existing entries."""

from alembic import op

revision = "0003_method_kind"
down_revision = "0002_entry_feedback"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("collections") as batch:
        batch.drop_constraint("ck_kind", type_="check")
        batch.create_check_constraint("ck_kind", "kind IN ('word', 'quote', 'riddle', 'method')")


def downgrade():
    # Refuse the downgrade while method collections exist: do not delete archives.
    with op.batch_alter_table("collections") as batch:
        batch.drop_constraint("ck_kind", type_="check")
        batch.create_check_constraint("ck_kind", "kind IN ('word', 'quote', 'riddle')")
