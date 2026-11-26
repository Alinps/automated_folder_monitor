
import pytest

from services.file_classifier import classify_file


@pytest.fixture
def categories():

    return {
        "Documents": [".pdf", ".docx", ".txt"],
        "Spreadsheets": [".xlsx", ".csv"],
        "Images": [".jpg", ".png"],
        "Videos": [".mp4", ".mkv"]
    }


def test_classify_pdf(categories):

    result = classify_file(
        "invoice.pdf",
        categories
    )

    assert result == "Documents"


def test_classify_spreadsheet(categories):

    result = classify_file(
        "employee.xlsx",
        categories
    )

    assert result == "Spreadsheets"


def test_classify_image(categories):

    result = classify_file(
        "photo.png",
        categories
    )

    assert result == "Images"


def test_classify_unsupported_file(categories):

    result = classify_file(
        "archive.zip",
        categories
    )

    assert result is None


def test_file_without_extension(categories):

    result = classify_file(
        "README",
        categories
    )

    assert result is None


def test_uppercase_extension(categories):

    result = classify_file(
        "invoice.PDF",
        categories
    )

    assert result == "Documents"


def test_pathlib_input(categories, tmp_path):

    file_path = tmp_path / "photo.png"

    result = classify_file(
        file_path,
        categories
    )

    assert result == "Images"
