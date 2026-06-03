"""Tests for CLI commands."""
from click.testing import CliRunner
from pydbmigrate.cli import cli


class TestCLI:
    def setup_method(self):
        self.runner = CliRunner()

    def test_cli_help(self):
        result = self.runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Usage:" in result.output

    def test_init_command_missing_db(self):
        result = self.runner.invoke(cli, ["init"])
        assert result.exit_code != 0

    def test_status_missing_db(self):
        result = self.runner.invoke(cli, ["status"])
        assert result.exit_code != 0

    def test_create_missing_db(self):
        result = self.runner.invoke(cli, ["create", "test"])
        assert result.exit_code != 0

    def test_up_missing_db(self):
        result = self.runner.invoke(cli, ["up"])
        assert result.exit_code != 0

    def test_down_missing_db(self):
        result = self.runner.invoke(cli, ["down"])
        assert result.exit_code != 0
