# Automated Folder Monitoring System

An event-driven Python application that continuously monitors a directory, detects newly created files, classifies them by file extension, and automatically organizes them into category-based folders.

The application uses **Watchdog** for real-time filesystem monitoring and provides logging, duplicate prevention, file stability validation, retry mechanisms, and graceful shutdown.

## Features

- **Real-time monitoring:** Detects newly created files using Watchdog.
- **Automatic file classification:** Classifies files based on their extensions.
- **File organization:** Moves files into category-specific directories.
- **File stability validation:** Waits until a file has finished copying before processing it.
- **Duplicate prevention:** Prevents the same file from being processed multiple times.
- **Collision handling:** Avoids overwriting existing files by generating unique filenames.
- **Retry mechanism:** Retries failed file-processing operations.
- **JSON configuration:** Defines file categories and supported extensions through a configuration file.
- **Logging:** Records application events, warnings, and errors.
- **Graceful shutdown:** Stops the monitoring process and worker thread safely.
- **Error handling:** Handles missing files, permission errors, invalid directories, and file movement failures.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Watchdog | Filesystem event monitoring |
| pathlib | Filesystem path handling |
| shutil | File movement |
| JSON | Configuration management |
| logging | Application logging |
| threading | Background file processing |
| queue | Thread-safe task management |
| pytest | Automated testing |

## Project Structure

```text
automated_folder_monitor/
│
├── config/
│   └── config.json
│
├── handlers/
│   ├── __init__.py
│   └── event_handler.py
│
├── services/
│   ├── __init__.py
│   ├── file_classifier.py
│   ├── file_validator.py
│   ├── file_organizer.py
│   └── folder_observer.py
│
├── utils/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── logger.py
│   └── notifier.py
│
├── logs/
│
├── tests/
│   ├── __init__.py
│   ├── test_config_loader.py
│   ├── test_event_handler.py
│   ├── test_file_classifier.py
│   ├── test_file_organizer.py
│   ├── test_file_validator.py
│   ├── test_folder_observer.py
│   ├── test_logger.py
│   └── test_notifier.py
│
├── main.py
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone <your-repository-url>
```

Navigate into the project directory:

```bash
cd automated_folder_monitor
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

For Linux/macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## Configuration

The application uses `config/config.json` to define supported file categories and extensions.

Example:

```json
{
    "categories": {
        "Documents": [".pdf", ".docx", ".txt", ".doc"],
        "Spreadsheets": [".xlsx", ".csv", ".xls"],
        "Images": [".jpg", ".jpeg", ".png", ".gif"],
        "Videos": [".mp4", ".mkv", ".avi"],
        "Audio": [".mp3", ".wav"],
        "Python": [".py"]
    }
}
```

You can customize the categories and extensions according to your requirements.

For example, to support ZIP files, add a new category:

```json
"Archives": [".zip", ".rar", ".7z"]
```

## How It Works

The application follows an event-driven architecture.

1. **Configuration loading:** Loads file categories and supported extensions from the JSON configuration.
2. **Directory validation:** Validates the incoming and destination directories.
3. **Folder monitoring:** Watchdog monitors the incoming directory for new files.
4. **Event handling:** Newly created files are added to a background processing queue.
5. **File validation:** Checks whether a file has finished copying.
6. **File classification:** Identifies the appropriate category using the file extension.
7. **File organization:** Moves the file into its corresponding category directory.
8. **Logging:** Records processing results and errors.
9. **Retry handling:** Retries eligible failed operations.
10. **Graceful shutdown:** Stops monitoring and finishes queued work when interrupted.

### Processing Architecture

```text
             Application Startup
                     |
                     v
             Load JSON Config
                     |
                     v
             Validate Directories
                     |
                     v
              Start Watchdog
                     |
                     v
           Detect Newly Created File
                     |
                     v
             Add to Processing Queue
                     |
                     v
             Check File Stability
                     |
                     v
              Classify File
                     |
              +------+------+
              |             |
           Supported     Unsupported
              |             |
              v             v
        Organize File    Log Warning
              |
              v
        Category Folder
              |
              v
        Log Success
```

## Running the Application

Start the application from the project root:

```bash
python main.py
```

The application prompts you to enter the directory that should be monitored.

Example:

```text
Enter the directory path to monitor:
/home/user/Downloads

Monitoring directory: /home/user/Downloads
Destination directory: /home/user/Downloads_processed

Folder monitoring started successfully.

Press CTRL+C to stop monitoring.
```

The application monitors the incoming directory continuously.

To stop monitoring, press:

```text
CTRL+C
```

The application performs a graceful shutdown.

## Example Directory Structure

Suppose the incoming directory contains:

```text
Downloads/
├── report.pdf
├── data.xlsx
├── photo.jpg
├── video.mp4
├── script.py
└── archive.zip
```

After processing, the destination directory will look like:

```text
Downloads_processed/
│
├── Documents/
│   └── report.pdf
│
├── Spreadsheets/
│   └── data.xlsx
│
├── Images/
│   └── photo.jpg
│
├── Videos/
│   └── video.mp4
│
└── Python/
    └── script.py
```

The unsupported `archive.zip` file is not moved and remains in the incoming directory.

## Logging

Application logs are stored in:

```text
logs/application.log
```

The logging system supports:

- Console logging.
- File logging.
- Log rotation.
- Automatic backup of previous log files.
- Different logging levels.

Log files are rotated when they reach 5 MB, with up to five backup files retained.

Example:

```text
2026-11-26 10:30:12 | INFO | folder_monitor | Monitoring started
2026-11-26 10:30:15 | INFO | folder_monitor | Processing file: report.pdf
2026-11-26 10:30:16 | INFO | folder_monitor | File organized successfully
```

## Running Tests

The project uses `pytest` for automated testing.

Run the complete test suite:

```bash
pytest -v
```

Run a specific test module:

```bash
pytest tests/test_file_organizer.py -v
```

Run tests with a short summary:

```bash
pytest -q
```

### Test Coverage

The test suite verifies:

- Configuration loading and validation.
- File classification.
- File stability checks.
- File organization and collision handling.
- Partial destination cleanup.
- Duplicate event prevention.
- Retry mechanisms.
- Background worker behavior.
- Folder observer startup and shutdown.
- Logging configuration.
- Notification handling.

### Test Results

**Latest test execution:**

```text
59 passed in 12.56s
```

All 59 tests passed successfully.

## Error Handling and Reliability

The application includes several reliability mechanisms:

| Scenario | Handling |
|---|---|
| Invalid incoming directory | Raises a directory validation error |
| Unsupported file extension | Logs a warning; does not move the file |
| File still being copied | Waits for file stability |
| Permission error | Retries eligible operations |
| Duplicate file event | Prevents duplicate processing |
| Existing destination filename | Generates a unique filename |
| File movement failure | Attempts to clean up incomplete destination |
| Processing failure | Applies configured retry limits |
| Application interruption | Performs graceful shutdown |

## Design Principles

The project follows these software engineering practices:

- Separation of concerns.
- Modular architecture.
- Reusable service functions.
- Object-oriented event handling.
- Centralized configuration.
- Structured logging.
- Exception handling.
- Unit testing with pytest.
- Background processing using threads and queues.

## Future Improvements

Potential enhancements include:

- Desktop notifications.
- GUI dashboard for monitoring.
- Support for recursive directory monitoring.
- Database-based file processing history.
- File processing statistics.
- Configurable monitoring rules.
- Web-based monitoring dashboard.
- Support for scheduled file cleanup.

## Author

Developed as a Python automation project to demonstrate filesystem monitoring, event-driven programming, multithreading, file management, exception handling, logging, and automated testing.

## License

This project is available for educational and personal use. Add a suitable open-source license if you intend to distribute it publicly.
