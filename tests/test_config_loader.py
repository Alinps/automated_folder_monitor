
import json

import pytest

from utils.config_loader import (
    load_config,
    ConfigurationError
)


def test_load_valid_config(tmp_path):

    config_data = {
        "categories": {
            "Documents": [".pdf", ".docx"],
            "Images": [".jpg", ".png"]
        }
    }

    config_file = tmp_path / "config.json"

    config_file.write_text(
        json.dumps(config_data),
        encoding="utf-8"
    )

    result = load_config(config_file)

    assert result["categories"]["Documents"] == [
        ".pdf",
        ".docx"
    ]


def test_missing_config_file(tmp_path):

    config_file = tmp_path / "missing.json"

    with pytest.raises(ConfigurationError):
        load_config(config_file)


def test_invalid_json(tmp_path):

    config_file = tmp_path / "config.json"

    config_file.write_text(
        "{ invalid json }",
        encoding="utf-8"
    )

    with pytest.raises(ConfigurationError):
        load_config(config_file)


def test_missing_categories(tmp_path):

    config_file = tmp_path / "config.json"

    config_file.write_text(
        json.dumps({"name": "Folder Monitor"}),
        encoding="utf-8"
    )

    with pytest.raises(ConfigurationError):
        load_config(config_file)


def test_duplicate_extensions(tmp_path):

    config_data = {
        "categories": {
            "Documents": [".pdf"],
            "Others": [".pdf"]
        }
    }

    config_file = tmp_path / "config.json"

    config_file.write_text(
        json.dumps(config_data),
        encoding="utf-8"
    )

    with pytest.raises(ConfigurationError):
        load_config(config_file)


def test_extension_normalization(tmp_path):

    config_data = {
        "categories": {
            "Documents": [".PDF", ".DOCX"]
        }
    }

    config_file = tmp_path / "config.json"

    config_file.write_text(
        json.dumps(config_data),
        encoding="utf-8"
    )

    result = load_config(config_file)

    assert result["categories"]["Documents"] == [
        ".pdf",
        ".docx"
    ]
