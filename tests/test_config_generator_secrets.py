import subprocess
import sys
import unittest
from pathlib import Path

from tools import config_generator


ROOT = Path(__file__).resolve().parents[1]
VALID_PRODUCTION_ENV = {
    "TENT_DATABASE_PASSWORD": "prod-db-8e7d13f4",
    "TENT_REDIS_PASSWORD": "prod-redis-4c9f8021",
    "TENT_AUTH_JWT_SECRET": "prod-jwt-6b2b9710",
}


class ConfigGeneratorSecretTests(unittest.TestCase):
    def test_production_loads_required_secrets_from_environment(self):
        config = config_generator.generate_config(
            "production",
            environ=VALID_PRODUCTION_ENV,
        )

        self.assertEqual(config["database"]["password"], "prod-db-8e7d13f4")
        self.assertEqual(config["redis"]["password"], "prod-redis-4c9f8021")
        self.assertEqual(config["auth"]["jwt_secret"], "prod-jwt-6b2b9710")
        self.assertEqual(config_generator.validate_required_production_secrets(config, "production"), [])

    def test_production_reports_missing_secret_keys_without_values(self):
        config = config_generator.generate_config("production", environ={})
        errors = config_generator.validate_required_production_secrets(config, "production")

        self.assertEqual(
            errors,
            [
                "database.password must be set with TENT_DATABASE_PASSWORD for production",
                "redis.password must be set with TENT_REDIS_PASSWORD for production",
                "auth.jwt_secret must be set with TENT_AUTH_JWT_SECRET for production",
            ],
        )

    def test_production_rejects_placeholder_like_secret_values(self):
        config = config_generator.generate_config(
            "production",
            environ={
                **VALID_PRODUCTION_ENV,
                "TENT_AUTH_JWT_SECRET": "changeme",
            },
        )
        errors = config_generator.validate_required_production_secrets(config, "production")

        self.assertEqual(
            errors,
            ["auth.jwt_secret must be set with TENT_AUTH_JWT_SECRET for production"],
        )
        self.assertNotIn("changeme", "\n".join(errors))

    def test_non_production_sample_generation_stays_compatible(self):
        config = config_generator.generate_config("development", environ={})

        self.assertEqual(config["database"]["password"], "")
        self.assertEqual(config["redis"]["password"], "")
        self.assertEqual(config["auth"]["jwt_secret"], "")
        self.assertEqual(config_generator.validate_required_production_secrets(config, "development"), [])

    def test_cli_fails_production_when_required_secrets_are_missing(self):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "config_generator.py"),
                "--env",
                "production",
                "--format",
                "json",
                "--stdout",
            ],
            cwd=ROOT,
            capture_output=True,
            env={},
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("database.password", result.stderr)
        self.assertIn("TENT_DATABASE_PASSWORD", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
