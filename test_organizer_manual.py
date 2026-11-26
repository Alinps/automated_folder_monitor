
from pathlib import Path

from utils.config_loader import load_config
from services.file_organizer import organize_file


# Load configuration.
config = load_config("config/config.json")

categories = config["categories"]

# Create test directories.
incoming = Path("incoming")
processed = Path("processed")

incoming.mkdir(exist_ok=True)

# Create sample files.
sample_files = [
    "invoice.pdf",
    "employee.xlsx",
    "photo.png",
    "archive.zip"
]

for filename in sample_files:

    file_path = incoming / filename

    file_path.write_text(
        f"Sample content for {filename}"
    )


# Organize files.
for file_path in incoming.iterdir():

    result = organize_file(
        file_path,
        processed,
        categories
    )

    if result:
        print(f"Organized: {file_path.name} -> {result}")
    else:
        print(f"Unsupported: {file_path.name}")
