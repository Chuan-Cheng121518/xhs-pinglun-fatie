"""Cover generation API routes."""
from fastapi import APIRouter

from models import CoverGenerateRequest, CoverGenerateResponse
from services.cover_runner import run_cover_generation
from bridge import COVER_STYLES

router = APIRouter(tags=["covers"])


@router.get("/covers/styles")
async def list_styles():
    """Return available cover styles."""
    return {"styles": COVER_STYLES}


@router.post("/covers/generate", response_model=CoverGenerateResponse)
async def generate_cover(req: CoverGenerateRequest):
    """Generate a cover image."""
    path, url = run_cover_generation(
        title=req.title,
        subtitle=req.subtitle,
        points=req.points,
        style=req.style,
    )
    return CoverGenerateResponse(image_path=path, style=req.style, url=url)
