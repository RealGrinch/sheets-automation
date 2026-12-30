"""Domain-specific errors with messages suitable for the CLI."""


class SheetsAutomationError(Exception):
    """Base error for recoverable application failures."""


class ConfigError(SheetsAutomationError):
    """Raised when YAML config is missing, invalid, or incomplete."""


class DataError(SheetsAutomationError):
    """Raised when input tables cannot be read or do not match the config."""


class SyncError(SheetsAutomationError):
    """Raised when Google Sheets sync is disabled or cannot be completed."""
