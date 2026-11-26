
from pathlib import Path


def classify_file(
    file_path: str | Path,
    categories: dict[str, list[str]]
) -> str | None:
    """
    Identify the category of a file based on its extension.

    Args:
        file_path: Path of the file to classify.
        categories: Dictionary containing categories and extensions.

    Returns:
        str | None: Matching category name or None if unsupported.
    """

    path = Path(file_path)

    # Extract the file extension.
    extension = path.suffix.lower()

    # Files without extensions are unsupported.
    if not extension:
        return None

    # Search for the matching category.
    for category, extensions in categories.items():

        normalized_extensions = {
            ext.lower() for ext in extensions
        }

        if extension in normalized_extensions:
            return category

    return None
