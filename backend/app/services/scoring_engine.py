"""Composite scoring: completeness, accuracy, timeliness, process (invisible to HR in product)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass
class ScoreDimensions:
    completeness: float
    accuracy: float
    timeliness: float
    process_adherence: float

    def composite(
        self,
        w_c: float = 0.25,
        w_a: float = 0.30,
        w_t: float = 0.20,
        w_p: float = 0.25,
    ) -> float:
        return (
            self.completeness * w_c
            + self.accuracy * w_a
            + self.timeliness * w_t
            + self.process_adherence * w_p
        )


def score_action(
    *,
    required_fields_filled: int,
    required_fields_total: int,
    accuracy_fields_correct: int,
    accuracy_fields_total: int,
    elapsed_seconds: float | None,
    sla_seconds: float | None,
    process_checklist_met: int,
    process_checklist_total: int,
) -> tuple[float, dict[str, Any]]:
    completeness = (
        100.0
        if required_fields_total == 0
        else min(100.0, 100.0 * required_fields_filled / required_fields_total)
    )
    accuracy = (
        100.0
        if accuracy_fields_total == 0
        else min(100.0, 100.0 * accuracy_fields_correct / accuracy_fields_total)
    )
    timeliness = 100.0
    if sla_seconds and sla_seconds > 0 and elapsed_seconds is not None:
        ratio = elapsed_seconds / sla_seconds
        if ratio <= 1:
            timeliness = 100.0
        elif ratio <= 1.5:
            timeliness = 80.0
        elif ratio <= 2:
            timeliness = 60.0
        else:
            timeliness = 40.0
    process_pct = (
        100.0
        if process_checklist_total == 0
        else min(100.0, 100.0 * process_checklist_met / process_checklist_total)
    )
    dims = ScoreDimensions(completeness, accuracy, timeliness, process_pct)
    composite = dims.composite()
    return composite, {
        "completeness": completeness,
        "accuracy": accuracy,
        "timeliness": timeliness,
        "process_adherence": process_pct,
        "weights": {"c": 0.25, "a": 0.30, "t": 0.20, "p": 0.25},
    }
