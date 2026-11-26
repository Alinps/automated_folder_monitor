
import pytest

from pathlib import Path

from services.file_organizer import (
    get_unique_destination,
    move_file,
    organize_file,
    FileOrganizationError
)


import shutil



@pytest.fixture
def categories():

    return {
        "Documents": [".pdf", ".docx"],
        "Spreadsheets": [".xlsx", ".csv"],
        "Images": [".jpg", ".png"]
    }


def test_organize_document(tmp_path, categories):

    incoming = tmp_path / "incoming"
    processed = tmp_path / "processed"

    incoming.mkdir()

    source = incoming / "invoice.pdf"
    source.write_text("Invoice content")

    result = organize_file(
        source,
        processed,
        categories
    )

    expected = processed / "Documents" / "invoice.pdf"

    assert result == expected
    assert expected.exists()
    assert not source.exists()


def test_organize_image(tmp_path, categories):

    source = tmp_path / "photo.png"
    source.write_text("Image content")

    result = organize_file(
        source,
        tmp_path / "processed",
        categories
    )

    assert result.name == "photo.png"
    assert result.parent.name == "Images"
    assert result.exists()


def test_unsupported_file(tmp_path, categories):

    source = tmp_path / "archive.zip"
    source.write_text("Archive content")

    result = organize_file(
        source,
        tmp_path / "processed",
        categories
    )

    assert result is None
    assert source.exists()


def test_duplicate_filename(tmp_path, categories):

    source1 = tmp_path / "invoice.pdf"
    source2 = tmp_path / "invoice_copy.pdf"

    source1.write_text("First invoice")
    source2.write_text("Second invoice")

    destination = tmp_path / "processed"

    first_result = organize_file(
        source1,
        destination,
        categories
    )

    # Create another source with the same filename.
    duplicate = tmp_path / "another" / "invoice.pdf"
    duplicate.parent.mkdir()
    duplicate.write_text("Third invoice")

    second_result = organize_file(
        duplicate,
        destination,
        categories
    )

    assert first_result.name == "invoice.pdf"
    assert second_result.name == "invoice_1.pdf"


def test_get_unique_destination(tmp_path):

    destination = tmp_path / "invoice.pdf"

    destination.write_text("First")

    result = get_unique_destination(destination)

    assert result.name == "invoice_1.pdf"


def test_move_missing_file(tmp_path):

    source = tmp_path / "missing.pdf"
    destination = tmp_path / "processed" / "missing.pdf"

    with pytest.raises(FileOrganizationError):
        move_file(source, destination)


def test_invalid_category_name(tmp_path):

    source = tmp_path / "invoice.pdf"
    source.write_text("Invoice")

    categories = {
        "../outside": [".pdf"]
    }

    with pytest.raises(FileOrganizationError):
        organize_file(
            source,
            tmp_path / "processed",
            categories
        )


def test_organize_missing_file(tmp_path, categories):

    source = tmp_path / "missing.pdf"

    with pytest.raises(FileOrganizationError):
        organize_file(
            source,
            tmp_path / "processed",
            categories
        )





def test_move_file_permission_error(tmp_path, monkeypatch):
    source = tmp_path / "report.pdf"
    destination = tmp_path / "processed" / "report.pdf"

    source.write_text("PDF content")

    def raise_permission_error(*args, **kwargs):
        raise PermissionError("Access denied")

    monkeypatch.setattr(
        shutil,
        "move",
        raise_permission_error,
    )

    with pytest.raises(FileOrganizationError):
        move_file(source, destination)

    assert source.exists()


def test_move_file_source_disappears(tmp_path):
    source = tmp_path / "missing.pdf"
    destination = tmp_path / "processed" / "missing.pdf"

    with pytest.raises(FileOrganizationError):
        move_file(source, destination)


def test_move_file_does_not_overwrite_existing_file(tmp_path):
    source = tmp_path / "report.pdf"
    destination = tmp_path / "processed" / "report.pdf"

    source.write_text("New content")

    destination.parent.mkdir()
    destination.write_text("Existing content")

    result = move_file(source, destination)

    assert result.name == "report_1.pdf"
    assert result.read_text() == "New content"
    assert destination.read_text() == "Existing content"
    assert not source.exists()


def test_move_file_creates_destination_directory(tmp_path):
    source = tmp_path / "report.pdf"
    destination = tmp_path / "new_folder" / "report.pdf"

    source.write_text("PDF content")

    result = move_file(source, destination)

    assert result.exists()
    assert result.read_text() == "PDF content"
    assert not source.exists()

def test_move_file_removes_partial_destination(
    tmp_path,
    monkeypatch,
):
    from services.file_organizer import (
        move_file,
        FileOrganizationError,
    )

    source = tmp_path / "report.pdf"
    destination = tmp_path / "processed" / "report.pdf"

    source.write_text("Original PDF content")

    def simulate_partial_move(source_path, destination_path):
        # Simulate a partially written destination file.
        Path(destination_path).write_text("Partial content")

        raise OSError("Simulated disk failure")

    monkeypatch.setattr(
        "services.file_organizer.shutil.move",
        simulate_partial_move,
    )

    with pytest.raises(FileOrganizationError):
        move_file(source, destination)

    # Original source must remain.
    assert source.exists()

    # Incomplete destination must be removed.
    assert not destination.exists()



def test_move_file_succeeds_after_previous_failure(
    tmp_path,
    monkeypatch,
):
    from services.file_organizer import (
        move_file,
        FileOrganizationError,
    )

    import services.file_organizer as organizer

    source = tmp_path / "report.pdf"
    destination = tmp_path / "processed" / "report.pdf"

    source.write_text("Original PDF content")

    original_move = organizer.shutil.move
    attempts = {"count": 0}

    def fail_once(source_path, destination_path):
        attempts["count"] += 1

        if attempts["count"] == 1:
            Path(destination_path).write_text("Partial content")
            raise OSError("Temporary disk failure")

        return original_move(source_path, destination_path)

    monkeypatch.setattr(
        organizer.shutil,
        "move",
        fail_once,
    )

    # First attempt should fail.
    with pytest.raises(FileOrganizationError):
        move_file(source, destination)

    assert source.exists()
    assert not destination.exists()

    # Second attempt should succeed.
    result = move_file(source, destination)

    assert result.exists()
    assert result.read_text() == "Original PDF content"
    assert not source.exists()
    assert attempts["count"] == 2