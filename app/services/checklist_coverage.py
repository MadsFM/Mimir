from __future__ import annotations

from collections import defaultdict
from uuid import UUID
import re

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.checklist import ChecklistItem, EngagementChecklistItem
from app.db.models.enums import ChecklistStatus


WSTG_TEST_ID_PATTERN = re.compile(r"^WSTG-[A-Z0-9]+-\d{2}$")


class WSTGCoverageResult(BaseModel):
    engagement_id: UUID
    total_tests: int
    completed_tests: int
    in_progress_tests: int
    untouched_tests: int
    missing_tests: list[str] = Field(default_factory=list)
    completed_statuses: list[str] = Field(default_factory=list)
    completion_ratio: float
    is_complete: bool


def extract_wstg_codes_from_markdown(markdown: str) -> list[str]:
    """
    Parse WSTG test IDs from the OWASP checklist markdown table.
    """
    discovered: list[str] = []

    for line in markdown.splitlines():
        if not line.strip().startswith("|"):
            continue

        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells:
            continue

        code = _normalize_markdown_cell(cells[0])
        if WSTG_TEST_ID_PATTERN.fullmatch(code):
            discovered.append(code)

    return sorted(set(discovered))


def get_engagement_wstg_coverage(
    db: Session,
    engagement_id: UUID,
    checklist_codes: list[str] | None = None,
    completed_statuses: set[ChecklistStatus] | None = None,
) -> WSTGCoverageResult:
    """
    Check whether an engagement has run through every WSTG checklist test.

    A test is counted as "completed" when at least one record for that test
    in the engagement has a completion status.
    """
    if completed_statuses is None:
        completed_statuses = {
            ChecklistStatus.COVERED,
            ChecklistStatus.BLOCKED,
            ChecklistStatus.NOT_APPLICABLE,
        }

    catalog_codes = checklist_codes or _load_wstg_codes_from_db(db)
    catalog_codes = sorted(set(catalog_codes))

    if not catalog_codes:
        return WSTGCoverageResult(
            engagement_id=engagement_id,
            total_tests=0,
            completed_tests=0,
            in_progress_tests=0,
            untouched_tests=0,
            missing_tests=[],
            completed_statuses=sorted(status.value for status in completed_statuses),
            completion_ratio=0.0,
            is_complete=False,
        )

    rows = db.execute(
        select(ChecklistItem.code, EngagementChecklistItem.status)
        .join(
            EngagementChecklistItem,
            EngagementChecklistItem.checklist_item_id == ChecklistItem.id,
        )
        .where(
            EngagementChecklistItem.engagement_id == engagement_id,
            ChecklistItem.code.in_(catalog_codes),
        )
    ).all()

    statuses_by_code: dict[str, set[ChecklistStatus]] = defaultdict(set)
    for code, status in rows:
        statuses_by_code[code].add(status)

    completed_codes: set[str] = set()
    in_progress_codes: set[str] = set()

    for code in catalog_codes:
        seen_statuses = statuses_by_code.get(code, set())
        if seen_statuses & completed_statuses:
            completed_codes.add(code)
        elif ChecklistStatus.IN_PROGRESS in seen_statuses:
            in_progress_codes.add(code)

    missing_codes = sorted(code for code in catalog_codes if code not in completed_codes)
    total_tests = len(catalog_codes)
    completed_tests = len(completed_codes)
    in_progress_tests = len(in_progress_codes)
    untouched_tests = total_tests - completed_tests - in_progress_tests
    completion_ratio = completed_tests / total_tests if total_tests else 0.0

    return WSTGCoverageResult(
        engagement_id=engagement_id,
        total_tests=total_tests,
        completed_tests=completed_tests,
        in_progress_tests=in_progress_tests,
        untouched_tests=untouched_tests,
        missing_tests=missing_codes,
        completed_statuses=sorted(status.value for status in completed_statuses),
        completion_ratio=completion_ratio,
        is_complete=completed_tests == total_tests,
    )


def _load_wstg_codes_from_db(db: Session) -> list[str]:
    rows = db.execute(
        select(ChecklistItem.code).where(ChecklistItem.code.like("WSTG-%"))
    ).all()
    return [code for code, in rows]


def _normalize_markdown_cell(raw_cell: str) -> str:
    return raw_cell.replace("`", "").replace("*", "").strip()
