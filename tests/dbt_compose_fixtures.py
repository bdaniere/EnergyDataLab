import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class DbtComposeFixtures(unittest.TestCase):
    def setUp(self):
        """Create an isolated project with a fake Docker executable."""
        self.temporary_directory = tempfile.TemporaryDirectory(prefix="dbt compose ")
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        (self.root / "scripts").mkdir()
        (self.root / "infra").mkdir()
        (self.root / "bin").mkdir()
        script = Path(__file__).resolve().parents[1] / "scripts" / "dbt-compose.sh"
        shutil.copy2(script, self.root / "scripts")
        docker = self.root / "bin" / "docker"
        docker.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\"\nexit 23\n")
        docker.chmod(0o755)
        self.environment = os.environ.copy()
        self.environment["PATH"] = f"{self.root / 'bin'}:{self.environment['PATH']}"

    def create_env_file(self):
        """Create a sample environment file in the isolated project."""
        (self.root / "infra" / ".env").write_text("EXAMPLE=value\n")

    def run_compose(self, *args):
        """Run the wrapper from outside the project using the fake Docker."""
        return subprocess.run(
            [self.root / "scripts" / "dbt-compose.sh", *args],
            cwd="/",
            env=self.environment,
            capture_output=True,
            text=True,
        )
