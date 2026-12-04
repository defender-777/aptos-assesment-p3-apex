"""Tests for database migrations."""
import pytest
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class TestMigrationFiles:
    """Test migration files exist and are valid."""

    def test_migration_file_exists(self):
        """Test that the initial migration file exists."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        assert migration_path.exists(), f"Migration file not found at {migration_path}"

    def test_migration_file_is_python(self):
        """Test that migration file is valid Python."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should contain required Alembic elements
        assert "revision:" in content
        assert "down_revision:" in content
        assert "def upgrade()" in content
        assert "def downgrade()" in content

    def test_migration_has_upgrade_operations(self):
        """Test that upgrade function has table creation operations."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should create all required tables
        required_tables = [
            'promotion_rule_set_versions',
            'promotion_rules',
            'carts',
            'cart_items',
            'quotes',
            'quote_lines',
            'quote_audits',
            'customer_redemptions',
        ]
        
        for table in required_tables:
            assert table in content, f"Table {table} not found in migration"

    def test_migration_has_downgrade_operations(self):
        """Test that downgrade function has table drop operations."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Downgrade section should drop all tables
        assert "def downgrade()" in content
        assert "op.drop_table" in content


class TestAlembicConfiguration:
    """Test Alembic configuration."""

    def test_alembic_ini_exists(self):
        """Test that alembic.ini exists."""
        alembic_ini = Path(__file__).parent.parent / "alembic.ini"
        assert alembic_ini.exists(), f"alembic.ini not found at {alembic_ini}"

    def test_alembic_env_exists(self):
        """Test that alembic/env.py exists."""
        env_py = Path(__file__).parent.parent / "alembic" / "env.py"
        assert env_py.exists(), f"env.py not found at {env_py}"

    def test_alembic_versions_directory_exists(self):
        """Test that alembic/versions directory exists."""
        versions_dir = Path(__file__).parent.parent / "alembic" / "versions"
        assert versions_dir.exists(), f"versions directory not found at {versions_dir}"
        assert versions_dir.is_dir()

    def test_alembic_env_imports_models(self):
        """Test that env.py imports our models."""
        env_path = Path(__file__).parent.parent / "alembic" / "env.py"
        with open(env_path, 'r') as f:
            content = f.read()
        
        # Should import our models
        assert "from app.core.database import Base" in content
        assert "from app.models import" in content
        assert "PromotionRule" in content


class TestMigrationContent:
    """Test migration SQL operations."""

    def test_upgrade_creates_primary_keys(self):
        """Test that upgrade creates primary key constraints."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Each table should have a primary key
        assert "PrimaryKeyConstraint" in content
        assert content.count("PrimaryKeyConstraint") >= 8  # 8 tables

    def test_upgrade_creates_foreign_keys(self):
        """Test that upgrade creates foreign key constraints."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should have foreign keys between related tables
        assert "ForeignKeyConstraint" in content

    def test_upgrade_creates_indexes(self):
        """Test that upgrade creates indexes."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should have indexes for important columns
        assert "op.create_index" in content

    def test_downgrade_drops_tables(self):
        """Test that downgrade drops tables."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should drop all created tables
        assert "op.drop_table" in content
        assert content.count("op.drop_table") >= 8  # At least 8 drop table operations

    def test_downgrade_drops_indexes(self):
        """Test that downgrade drops indexes."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Should drop all created indexes
        assert "op.drop_index" in content


class TestMigrationMonetaryFields:
    """Test that migrations use integer minor units for money."""

    def test_all_monetary_fields_are_integer(self):
        """Test that all monetary fields use Integer type, not Float."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Monetary fields should use sa.Integer
        monetary_fields = [
            'unit_price_minor',
            'line_subtotal_minor',
            'allocated_discount_minor',
            'line_total_minor',
            'subtotal_minor',
            'total_discount_minor',
            'total_minor',
            'discount_amount_minor',
        ]
        
        for field in monetary_fields:
            # Check that the field is defined with Integer type
            assert f"'{field}'" in content
            # Find the context around this field and check it's Integer
            field_index = content.find(f"'{field}'")
            if field_index != -1:
                # Check nearby context (should be sa.Integer)
                context = content[max(0, field_index-50):field_index+100]
                assert "sa.Integer()" in context or "Integer()" in context


class TestMigrationReversibility:
    """Test that migrations can be reversed."""

    def test_upgrade_and_downgrade_symmetry(self):
        """Test that upgrade and downgrade operations mirror each other."""
        migration_path = Path(__file__).parent.parent / "alembic" / "versions" / "001_initial_schema.py"
        with open(migration_path, 'r') as f:
            content = f.read()
        
        # Count create vs drop operations
        create_ops = content.count("op.create_table")
        drop_ops = content.count("op.drop_table")
        assert create_ops == drop_ops, "Asymmetric create/drop operations"
        
        create_index_ops = content.count("op.create_index")
        drop_index_ops = content.count("op.drop_index")
        assert create_index_ops == drop_index_ops, "Asymmetric index create/drop operations"
