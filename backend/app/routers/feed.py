from typing import Dict, List, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_active_user
from app.database import get_db
from app.models import AuditLog, Bookmark, Comment, FeedPost, User, Vote
from app.schemas import CommentCreate, CommentOut, FeedPostCreate, FeedPostOut

router = APIRouter(prefix="/api/feed", tags=["feed"])


@router.get("/posts", response_model=List[FeedPostOut])
def get_feed_posts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    posts = (
        db.query(FeedPost)
        .options(
            joinedload(FeedPost.author),
            joinedload(FeedPost.comments).joinedload(Comment.user),
        )
        .order_by(FeedPost.created_at.desc())
        .all()
    )

    if not posts:
        return []

    post_ids = [p.id for p in posts]
    user_votes: Dict[int, str] = {
        v.post_id: v.vote_type
        for v in db.query(Vote).filter(Vote.user_id == current_user.id, Vote.post_id.in_(post_ids)).all()
    }
    user_bookmarks = {
        b.post_id
        for b in db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.post_id.in_(post_ids))
        .all()
    }

    out_posts: List[FeedPostOut] = []
    for post in posts:
        sorted_comments = sorted(post.comments, key=lambda c: c.created_at)
        comments_out = [
            CommentOut(
                id=c.id,
                post_id=c.post_id,
                user_id=c.user_id,
                username=c.user.username if c.user else "Anonymous",
                content=c.content,
                created_at=c.created_at,
            )
            for c in sorted_comments
        ]

        out_posts.append(
            FeedPostOut(
                id=post.id,
                title=post.title,
                content=post.content,
                type=post.type,
                author_id=post.author_id,
                author_username=post.author.username if post.author else "Anonymous",
                upvotes=post.upvotes,
                bookmarks=post.bookmarks,
                tags=post.tags,
                created_at=post.created_at,
                comments=comments_out,
                has_upvoted=user_votes.get(post.id) == "upvote",
                has_bookmarked=post.id in user_bookmarks,
            )
        )

    return out_posts


@router.post("/post", response_model=FeedPostOut)
def create_feed_post(
    post_in: FeedPostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    post = FeedPost(
        title=post_in.title.strip(),
        content=post_in.content.strip(),
        type=post_in.type,
        author_id=current_user.id,
        tags=post_in.tags,
        upvotes=0,
        bookmarks=0,
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    db.add(
        AuditLog(
            user_id=current_user.id,
            action="FEED_POST",
            target_type="feed_post",
            target_id=post.id,
            details=f"Created feed post: {post.title} ({post.type})",
        )
    )
    db.commit()

    return FeedPostOut(
        id=post.id,
        title=post.title,
        content=post.content,
        type=post.type,
        author_id=post.author_id,
        author_username=current_user.username,
        upvotes=0,
        bookmarks=0,
        tags=post.tags,
        created_at=post.created_at,
        comments=[],
        has_upvoted=False,
        has_bookmarked=False,
    )


@router.post("/posts/{post_id}/vote")
def vote_post(
    post_id: int,
    vote_type: Literal["upvote", "downvote"] = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    post = db.query(FeedPost).filter(FeedPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing_vote = (
        db.query(Vote).filter(Vote.user_id == current_user.id, Vote.post_id == post_id).first()
    )

    has_upvoted = False
    if existing_vote:
        if existing_vote.vote_type == vote_type:
            db.delete(existing_vote)
            if vote_type == "upvote":
                post.upvotes = max(0, post.upvotes - 1)
        else:
            existing_vote.vote_type = vote_type
            if vote_type == "upvote":
                post.upvotes += 1
                has_upvoted = True
            else:
                post.upvotes = max(0, post.upvotes - 1)
    else:
        db.add(Vote(user_id=current_user.id, post_id=post_id, vote_type=vote_type))
        if vote_type == "upvote":
            post.upvotes += 1
            has_upvoted = True

    db.commit()
    db.refresh(post)
    return {"upvotes": post.upvotes, "has_upvoted": has_upvoted}


@router.post("/posts/{post_id}/bookmark")
def toggle_bookmark(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    post = db.query(FeedPost).filter(FeedPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.post_id == post_id)
        .first()
    )
    if existing:
        db.delete(existing)
        post.bookmarks = max(0, post.bookmarks - 1)
        has_bookmarked = False
    else:
        db.add(Bookmark(user_id=current_user.id, post_id=post_id))
        post.bookmarks += 1
        has_bookmarked = True

    db.commit()
    db.refresh(post)
    return {"bookmarks": post.bookmarks, "has_bookmarked": has_bookmarked}


@router.post("/posts/{post_id}/comment", response_model=CommentOut)
def comment_post(
    post_id: int,
    comment_in: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    post = db.query(FeedPost).filter(FeedPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    comment = Comment(
        post_id=post_id,
        user_id=current_user.id,
        content=comment_in.content.strip(),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    return CommentOut(
        id=comment.id,
        post_id=comment.post_id,
        user_id=comment.user_id,
        username=current_user.username,
        content=comment.content,
        created_at=comment.created_at,
    )
