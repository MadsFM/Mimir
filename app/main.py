from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.api.deps.auth import require_auth_unless_public
from app.api.routes.auth import router as auth_router
from app.core.config import settings
from app.db.models.engagements import Engagement
from app.db.session import get_db
from app.services.checklist_coverage import WSTGCoverageResult, get_engagement_wstg_coverage


app = FastAPI(
    title=settings.app_name,
    dependencies=[Depends(require_auth_unless_public)],
)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/engagements/{engagement_id}/coverage/wstg",
    response_model=WSTGCoverageResult,
    tags=["coverage"],
)
def wstg_coverage(engagement_id: UUID, db: Session = Depends(get_db)) -> WSTGCoverageResult:
    engagement = db.get(Engagement, engagement_id)
    if engagement is None:
        raise HTTPException(status_code=404, detail="Engagement not found")

    return get_engagement_wstg_coverage(db, engagement_id)
