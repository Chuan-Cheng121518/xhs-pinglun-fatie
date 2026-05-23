"""Pydantic models for XHS Dashboard API."""
from pydantic import BaseModel, Field
from typing import Optional, Any
from enum import Enum


# --- Enums ---
class TaskType(str, Enum):
    COMMENT_BATCH = "comment_batch"
    COMMENT_SINGLE = "comment_single"
    COMMENT_VERIFY = "comment_verify"
    NOTE_PUBLISH = "note_publish"
    COVER_GEN = "cover_gen"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LogLevel(str, Enum):
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    SUCCESS = "success"
    PROGRESS = "progress"


# --- Comment Models ---
class CommentSearchRequest(BaseModel):
    keywords: list[str]
    port: int = 9222
    account: str = "account_a"
    max_age_days: int = 14
    no_exclude: bool = False


class FeedItem(BaseModel):
    feed_id: str
    title: str
    author: str
    xsec_token: str
    time_label: str = ""
    is_ad: bool = False


class CommentSearchResponse(BaseModel):
    feeds: list[FeedItem]
    total_found: int
    filtered: int
    skipped_dedup: int


class CommentRunRequest(BaseModel):
    keywords: list[str]
    max_comments: int = 40
    delay: int = 40
    max_age_days: int = 14
    dry_run: bool = False
    accounts: list[str] = ["account_a"]
    no_exclude: bool = False


class CommentVerifyRequest(BaseModel):
    keywords: list[str]
    check_text: str
    max_check: int = 10
    port: int = 9222


class CommentTemplateCreate(BaseModel):
    text: str


class CommentTemplateUpdate(BaseModel):
    text: Optional[str] = None
    is_active: Optional[bool] = None


class CommentTemplateResponse(BaseModel):
    id: int
    text: str
    is_active: bool
    sort_order: int
    created_at: str
    updated_at: str


# --- Note Models ---
class NotePublishRequest(BaseModel):
    title: str = Field(max_length=20)
    content: str
    subtitle: str = ""
    points: list[str] = []
    cover_style: str = "auto"
    image_path: str = ""
    auto_publish: bool = True
    port: int = 9222
    account: Optional[str] = None


class NoteHistoryResponse(BaseModel):
    id: int
    title: str
    content: str
    cover_path: Optional[str]
    cover_style: Optional[str]
    note_url: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: str


# --- Cover Models ---
class CoverGenerateRequest(BaseModel):
    title: str
    subtitle: str = ""
    points: list[str] = []
    style: str = "xhs_red"


class CoverGenerateResponse(BaseModel):
    image_path: str
    style: str
    url: str


# --- Task Models ---
class TaskResponse(BaseModel):
    id: str
    type: str
    status: str
    params_json: str
    result_json: Optional[str]
    error_message: Optional[str]
    account: Optional[str]
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]


class TaskLogEntry(BaseModel):
    seq: int
    level: str
    message: str
    created_at: str


class TaskDetailResponse(TaskResponse):
    logs: list[TaskLogEntry] = []


# --- Account Models ---
class AccountStatus(BaseModel):
    name: str
    port: int
    chrome_running: bool
    logged_in: bool
    label: str


# --- Settings Models ---
class SettingsUpdate(BaseModel):
    settings: dict[str, str]


# --- Dashboard Models ---
class DashboardStats(BaseModel):
    tasks_today: int
    comments_posted: int
    notes_published: int
    active_tasks: int
