"""FastAPI application entry point."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from config import COVERS_DIR, DATA_DIR
from database import init_db

templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown events."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(COVERS_DIR, exist_ok=True)
    init_db()
    yield


app = FastAPI(title="XHS Dashboard", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.mount("/covers", StaticFiles(directory=COVERS_DIR), name="covers")


@app.get("/")
async def root():
    """Redirect to dashboard."""
    return RedirectResponse(url="/dashboard")


# Page routes - pass active_page to template for nav highlighting
def _page(page: str, request: Request):
    return templates.TemplateResponse(request, f"{page}.html", {
        "active_page": page,
    })

@app.get("/dashboard")
async def dashboard_page(request: Request): return _page("dashboard", request)

@app.get("/comments")
async def comments_page(request: Request): return _page("comments", request)

@app.get("/notes")
async def notes_page(request: Request): return _page("notes", request)

@app.get("/covers")
async def covers_page(request: Request): return _page("covers", request)

@app.get("/tasks")
async def tasks_page(request: Request): return _page("tasks", request)

@app.get("/settings")
async def settings_page(request: Request): return _page("settings", request)


# Import and register API routers
from routers.dashboard import router as dashboard_router     # noqa: E402
from routers.covers import router as covers_router           # noqa: E402
from routers.tasks import router as tasks_router             # noqa: E402
from routers.comments import router as comments_router       # noqa: E402
from routers.notes import router as notes_router             # noqa: E402
from routers.accounts import router as accounts_router       # noqa: E402
from routers.settings import router as settings_router       # noqa: E402

app.include_router(dashboard_router, prefix="/api")
app.include_router(covers_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(comments_router, prefix="/api")
app.include_router(notes_router, prefix="/api")
app.include_router(accounts_router, prefix="/api")
app.include_router(settings_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
