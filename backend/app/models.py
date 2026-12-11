import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="Employee", nullable=False)
    department = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    knowledge_items = relationship("KnowledgeItem", back_populates="owner")
    contributions = relationship(
        "Contribution",
        foreign_keys="Contribution.contributor_id",
        back_populates="contributor",
    )
    feed_posts = relationship("FeedPost", back_populates="author")
    comments = relationship("Comment", back_populates="user")
    notifications = relationship("Notification", back_populates="user")


class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # file, git, wiki, web
    file_path = Column(String(555), nullable=True)
    source_url = Column(String(555), nullable=True)
    department = Column(String(100), nullable=False)
    tags = Column(String(255), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    version = Column(String(20), default="1.0.0")
    status = Column(String(50), default="Approved", index=True)  # Pending, Approved, Rejected
    permission = Column(String(50), default="Public", index=True)  # Public, Department, Admin
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    owner = relationship("User", back_populates="knowledge_items")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("knowledge_items.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    keywords = Column(String(500), nullable=True)
    topic = Column(String(255), nullable=True)
    named_entities = Column(Text, nullable=True)
    faiss_id = Column(Integer, nullable=True, index=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("KnowledgeItem", back_populates="chunks")


class GitRepository(Base):
    __tablename__ = "git_repositories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    clone_url = Column(String(555), nullable=False)
    status = Column(String(50), default="Pending")  # Pending, Cloning, Indexing, Ready, Failed
    error_message = Column(Text, nullable=True)
    last_synced = Column(DateTime(timezone=True), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class WikiSource(Base):
    __tablename__ = "wiki_sources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # Confluence, Notion, Wiki
    source_url = Column(String(555), nullable=False)
    status = Column(String(50), default="Pending")  # Pending, Fetching, Indexing, Ready, Failed
    error_message = Column(Text, nullable=True)
    last_synced = Column(DateTime(timezone=True), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Contribution(Base):
    __tablename__ = "contributions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    item_type = Column(String(50), nullable=False)  # document, repo, wiki
    source_url = Column(String(555), nullable=True)
    file_path = Column(String(555), nullable=True)
    department = Column(String(100), nullable=False)
    tags = Column(String(255), nullable=True)
    permission = Column(String(50), default="Public")
    contributor_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(50), default="Pending", index=True)  # Pending, Approved, Rejected, ChangesRequested
    comments = Column(Text, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    contributor = relationship("User", foreign_keys=[contributor_id], back_populates="contributions")
    reviewer = relationship("User", foreign_keys=[reviewer_id])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(255), nullable=False)
    target_type = Column(String(100), nullable=True)
    target_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class SearchLog(Base):
    __tablename__ = "search_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    response_time_ms = Column(Integer, default=0)
    confidence_score = Column(Float, default=0.0)
    failed_search = Column(Boolean, default=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class FeedPost(Base):
    __tablename__ = "feed_posts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    type = Column(String(50), default="Post")  # Announcement, Post, Question
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    upvotes = Column(Integer, default=0)
    bookmarks = Column(Integer, default=0)
    tags = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    author = relationship("User", back_populates="feed_posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")


class Vote(Base):
    __tablename__ = "feed_votes"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_feed_vote_user_post"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("feed_posts.id"), nullable=False)
    vote_type = Column(String(20), nullable=False)  # upvote, downvote


class Bookmark(Base):
    __tablename__ = "feed_bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_feed_bookmark_user_post"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("feed_posts.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("feed_posts.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    post = relationship("FeedPost", back_populates="comments")
    user = relationship("User", back_populates="comments")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="system")
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")
