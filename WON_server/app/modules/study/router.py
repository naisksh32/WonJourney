from fastapi import APIRouter
from app.utils.response import success

router = APIRouter(tags=["Study"])

@router.get("/progress/status")
async def get_study_progress():
    return success({"progress": {}})

@router.post("/progress/update")
async def update_study_progress():
    return success({"message": "updated"})
