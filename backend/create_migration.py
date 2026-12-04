#!/usr/bin/env python
"""Script to create an Alembic migration."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from alembic.config import Config
from alembic.command import revision

config = Config("alembic.ini")
revision(config, message="Initial schema: promotions, carts, quotes, redemptions", autogenerate=True)
print("✓ Migration file created")
