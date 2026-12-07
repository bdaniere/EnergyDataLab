if __package__:
    from .dbt_compose_fixtures import DbtComposeFixtures
else:
    from dbt_compose_fixtures import DbtComposeFixtures


class DbtComposeTest(DbtComposeFixtures):
    def test_missing_environment_file_stops_before_docker(self):
        """Reject a missing environment file before launching Docker."""
        result = self.run_compose("build", "dbt")
        self.assertEqual(result.returncode, 1)
        self.assertIn("is missing", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_existing_file_forwards_arguments_and_exit_code(self):
        """Use the project environment file and preserve Compose arguments."""
        self.create_env_file()
        result = self.run_compose("run", "--rm", "dbt", "test arg")
        self.assertEqual(result.returncode, 23)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "compose",
                "--env-file",
                str(self.root / "infra" / ".env"),
                "-f",
                str(self.root / "infra" / "docker-compose.yml"),
                "run",
                "--rm",
                "dbt",
                "test arg",
            ],
        )
