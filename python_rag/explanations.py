"""Curated explanation choices; selection never supplies new answer prose."""

from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def _overrides():
    return json.loads(Path(__file__).with_name("answer_units.json").read_text(encoding="utf-8"))


def explanation_units(record):
    key = f"{record['id']}@{record.get('version', '')}"
    units = _overrides().get(key)
    if units is None:
        summary = record.get("summary")
        units = [{"text": summary, "passages": list(range(1, len(record["passages"]) + 1))}] if summary else []
    result = []
    for number, unit in enumerate(units, start=1):
        if (not isinstance(unit["text"], str) or not unit["text"].strip()
                or not unit["passages"] or any(type(p) is not int or p < 1 or p > len(record["passages"])
                                             for p in unit["passages"])):
            raise ValueError("An explanation has invalid text or source passages")
        result.append({"id": f"E{number}", "text": unit["text"], "passages": unit["passages"]})
    return result
