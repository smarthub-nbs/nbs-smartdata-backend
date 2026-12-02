from rest_framework.exceptions import ValidationError

from .models import DatasetFile
from .structured_data import build_structured_payload

CITATION_COLUMNS = ("indicator_name", "area_name", "time_name")
VALUE_COLUMNS = frozenset({"data_value", "datavalue", "value"})
REVISIONS = ("provisional", "revised", "final")


def latest_metadata(dataset):
    return dataset.metadata.order_by("-created_at").first()


def primary_file(dataset):
    return (
        DatasetFile.objects.filter(
            dataset_version__dataset=dataset,
            is_primary=True,
        )
        .order_by("-created_at")
        .first()
    )


def _sample(dataset_file):
    try:
        return build_structured_payload(dataset_file, 0, 50)
    except ValidationError:
        return None


def _cell(row, name):
    for key, value in row.items():
        if str(key).strip().lower() == name:
            return "" if value is None else str(value).strip()
    return ""


def _row_is_cited(row):
    if not isinstance(row, dict):
        return False
    if not all(_cell(row, name) for name in CITATION_COLUMNS):
        return False
    for key, value in row.items():
        if str(key).strip().lower() not in VALUE_COLUMNS:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if number == number:
            return True
    return False


def is_cited_series(dataset):
    dataset_file = primary_file(dataset)
    if dataset_file is None:
        return False
    payload = _sample(dataset_file)
    if not payload:
        return False
    columns = {
        str(column).strip().lower() for column in payload.get("columns") or []
    }
    return set(CITATION_COLUMNS).issubset(columns)


def citation_publish_errors(dataset):
    if not is_cited_series(dataset):
        return {}

    metadata = latest_metadata(dataset)
    errors = {}
    if metadata is None or not (metadata.unit or "").strip():
        errors["unit"] = ["Enter the unit before publishing this series."]
    if metadata is None or metadata.revision not in REVISIONS:
        errors["revision"] = [
            "A reviewer must set provisional, revised, or final before publishing."
        ]

    payload = _sample(primary_file(dataset)) or {}
    rows = payload.get("rows") or []
    if not any(_row_is_cited(row) for row in rows):
        errors["file"] = [
            "The file has no row with an indicator, area, period, and value."
        ]
    return errors
