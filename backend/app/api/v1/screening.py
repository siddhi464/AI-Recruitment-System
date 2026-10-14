from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.screening import ScreeningRequest, ScreeningResponse
from app.services.screening_service import ScreeningService

from fastapi import Depends
from app.dependencies.auth import get_current_user

router = APIRouter(
    prefix="/screening",
    tags=["Screening"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "",
    response_model=ScreeningResponse,
)
def screen_candidates(
    request: ScreeningRequest,
    db: Session = Depends(get_db),
):
    try:
        return ScreeningService.screen_candidates(
            db=db,
            request=request,
        )

    except ValueError as exc:
        message = str(exc)

        if message == "Job not found.":
            raise HTTPException(
                status_code=404,
                detail=message,
            )

        raise HTTPException(
            status_code=400,
            detail=message,
        )