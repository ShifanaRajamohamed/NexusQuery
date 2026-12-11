from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

DepartmentType = Literal["Engineering", "HR", "Finance", "Operations"]
RoleType = Literal["Employee", "Team Lead", "Admin"]
PermissionType = Literal["Public", "Department", "Admin"]


# --- Auth Schemas ---

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    department: DepartmentType


class UserLogin(BaseModel):
    username_or_email: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)


class ChangePassword(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


class AdminPasswordReset(BaseModel):
    new_password: str = Field(..., min_length=6, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[str] = None
    email: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    role: str
    department: str
    is_active: bool
    created_at: datetime


# --- Knowledge Hub Schemas ---

class KnowledgeItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    type: str
    file_path: Optional[str] = None
    source_url: Optional[str] = None
    department: str
    tags: Optional[str] = None
    owner_id: Optional[int] = None
    version: str
    status: str
    permission: str
    created_at: datetime


class DocumentChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    content: str
    summary: Optional[str] = None
    keywords: Optional[str] = None
    topic: Optional[str] = None
    named_entities: Optional[str] = None
    faiss_id: Optional[int] = None
    metadata_json: Optional[str] = None
    created_at: datetime


# --- GitQuery Schemas ---

class GitRepositoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    clone_url: str = Field(..., min_length=1, max_length=555)


class GitRepositoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    clone_url: str
    status: str
    error_message: Optional[str] = None
    last_synced: Optional[datetime] = None
    owner_id: Optional[int] = None
    created_at: datetime


# --- WikiQuery Schemas ---

class WikiSourceCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    type: Literal["Confluence", "Notion", "Wiki"]
    source_url: str = Field(..., min_length=1, max_length=555)


class WikiSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    type: str
    source_url: str
    status: str
    error_message: Optional[str] = None
    last_synced: Optional[datetime] = None
    owner_id: Optional[int] = None
    created_at: datetime


# --- Contributions Schemas ---

class ContributionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    item_type: Literal["document", "repo", "wiki"]
    source_url: Optional[str] = Field(default=None, max_length=555)
    department: DepartmentType
    tags: Optional[str] = Field(default=None, max_length=255)
    permission: PermissionType = "Public"


class ContributionReview(BaseModel):
    status: Literal["Approved", "Rejected", "ChangesRequested"]
    comments: Optional[str] = Field(default=None, max_length=2000)


class ContributionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    item_type: str
    source_url: Optional[str] = None
    file_path: Optional[str] = None
    department: str
    tags: Optional[str] = None
    permission: str
    contributor_id: int
    contributor_username: Optional[str] = None
    status: str
    comments: Optional[str] = None
    reviewer_id: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime


# --- Search & Chat Schemas ---

class SearchQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)


class SourceCitation(BaseModel):
    chunk_id: Optional[int] = None
    document_id: int
    title: str
    type: str
    source_url: Optional[str] = None
    file_path: Optional[str] = None
    chunk_content: str
    confidence: float


class SearchResultOut(BaseModel):
    answer: str
    confidence_score: float
    citations: List[SourceCitation]
    related_questions: List[str]


# --- Feed / Collaborative Schemas ---

class FeedPostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1, max_length=10000)
    type: Literal["Announcement", "Post", "Question"] = "Post"
    tags: Optional[str] = Field(default=None, max_length=255)


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    user_id: int
    username: str
    content: str
    created_at: datetime


class FeedPostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    type: str
    author_id: int
    author_username: str
    upvotes: int
    bookmarks: int
    tags: Optional[str] = None
    created_at: datetime
    comments: List[CommentOut] = []
    has_upvoted: bool = False
    has_bookmarked: bool = False


# --- Notification Schemas ---

class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime


# --- Audit Logs ---

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    details: Optional[str] = None
    timestamp: datetime
