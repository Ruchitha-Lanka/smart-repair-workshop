import json
from pathlib import Path


DATA_DIRECTORY = Path(__file__).resolve().parent / "data"


class StorageError(Exception):
    pass


def _file_path(file_name):
    return DATA_DIRECTORY / file_name


def load_records(file_name):
    try:
        DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise StorageError(f"Could not access the data directory: {error}") from error
    path = _file_path(file_name)

    if not path.exists():
        save_records(file_name, [])
        return []

    try:
        contents = path.read_text(encoding="utf-8")
        if not contents.strip():
            return []
        records = json.loads(contents)
    except json.JSONDecodeError as error:
        raise StorageError(
            f"{path.name} contains invalid JSON. Correct or restore the file "
            "before starting the application."
        ) from error
    except UnicodeDecodeError as error:
        raise StorageError(f"{path.name} is not valid UTF-8 text.") from error
    except OSError as error:
        raise StorageError(f"Could not read {path.name}: {error}") from error

    if not isinstance(records, list):
        raise StorageError(f"{path.name} must contain a JSON list of records.")
    if any(not isinstance(record, dict) for record in records):
        raise StorageError(f"Every record in {path.name} must be a JSON object.")

    return records


def save_records(file_name, records):
    path = _file_path(file_name)
    temporary_path = path.with_suffix(path.suffix + ".tmp")

    try:
        DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(
            json.dumps(records, indent=4, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary_path.replace(path)
    except OSError as error:
        raise StorageError(f"Could not save {path.name}: {error}") from error
