import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import ConfigurationError
from app.db import get_connection


class BookingDatabaseConfigTests(unittest.TestCase):
    @patch("app.db.psycopg.connect")
    def test_database_credentials_are_required(self, connect):
        with patch.dict(
            os.environ,
            {"DB_USER": "", "DB_PASSWORD": ""}
        ):
            with self.assertRaisesRegex(ConfigurationError, "DB_USER"):
                get_connection()

        connect.assert_not_called()

    @patch("app.db.psycopg.connect")
    def test_invalid_database_port_is_rejected(self, connect):
        with patch.dict(
            os.environ,
            {
                "DB_USER": "test-user",
                "DB_PASSWORD": "test-only",
                "DB_PORT": "70000"
            }
        ):
            with self.assertRaisesRegex(ConfigurationError, "DB_PORT"):
                get_connection()

        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
