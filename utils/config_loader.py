
import json
import logging

from pathlib import Path


logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when the application configuration is invalid."""


def load_config(config_path: str | Path) -> dict:
    """
    Load and validate the application configuration.

    Args:
        config_path: Path to the JSON configuration file.

    Returns:
        dict: Validated configuration dictionary.

    Raises:
        ConfigurationError: If configuration is missing or invalid.
    """

    path = Path(config_path)

    # Check whether the configuration file exists.
    if not path.exists():
        raise ConfigurationError(
            f"Configuration file not found: {path}"
        )

    # Ensure the supplied path is a file.
    if not path.is_file():
        raise ConfigurationError(
            f"Configuration path is not a file: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            config = json.load(file)

    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"Invalid JSON configuration: {exc}"
        ) from exc

    except OSError as exc:
        raise ConfigurationError(
            f"Unable to read configuration file: {exc}"
        ) from exc

    # Validate the root structure.
    if not isinstance(config, dict):
        raise ConfigurationError(
            "Configuration root must be a JSON object."
        )

    if "categories" not in config:
        raise ConfigurationError(
            "Missing 'categories' in configuration."
        )

    categories = config["categories"]

    if not isinstance(categories, dict) or not categories:
        raise ConfigurationError(
            "'categories' must be a non-empty object."
        )

    validated_categories = {}
    used_extensions = set()

    for category, extensions in categories.items():

        # Validate category name.
        if not isinstance(category, str) or not category.strip():
            raise ConfigurationError(
                "Category names must be non-empty strings."
            )

        # Validate extension list.
        if not isinstance(extensions, list) or not extensions:
            raise ConfigurationError(
                f"Extensions for '{category}' must be a non-empty list."
            )

        normalized_extensions = []

        for extension in extensions:

            if not isinstance(extension, str):
                raise ConfigurationError(
                    f"Invalid extension in category '{category}'."
                )

            extension = extension.strip().lower()

            if not extension.startswith(".") or extension == ".":
                raise ConfigurationError(
                    f"Invalid extension: {extension}"
                )

            if extension in used_extensions:
                raise ConfigurationError(
                    f"Duplicate extension detected: {extension}"
                )

            used_extensions.add(extension)
            normalized_extensions.append(extension)

        validated_categories[category.strip()] = normalized_extensions

    config["categories"] = validated_categories

    logger.info("Configuration loaded successfully.")

    return config
