"""
Configuration management for Airtable utilities.

Provides centralized environment variable handling with validation.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def get_env_var(name: str, required: bool = True, default: Optional[str] = None) -> Optional[str]:
    """
    Get an environment variable with optional validation.

    Args:
        name: Name of the environment variable
        required: If True, raises EnvironmentError when missing
        default: Default value if not required and missing

    Returns:
        The environment variable value or default

    Raises:
        EnvironmentError: If required variable is missing or empty
    """
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise EnvironmentError(f"Required environment variable '{name}' is missing or empty.")
    return value


class Config:
    """
    Configuration container for Airtable settings.

    Usage:
        config = Config()
        # Access Airtable settings
        api_key = config.airtable_api_key
    """

    def __init__(self):
        """Initialize configuration from environment variables."""
        # Airtable settings (always required)
        self.airtable_api_key = get_env_var("AIRTABLE_API_KEY")
        self.airtable_base_id = get_env_var("AIRTABLE_BASE_ID")
        self.airtable_table_name = get_env_var("AIRTABLE_TABLE_NAME", required=False)

    @classmethod
    def for_airtable_only(cls) -> "Config":
        """Create config with Airtable settings validated."""
        return cls()
