from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import crud
from app.db.models import Post
from app.db.schemas import PostCreate, PostUpdate, PostRead
from app.db.session import get_db
from app.services.post_service import PostService

from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Any, Optional
from datetime import datetime

from app.db.session import get_db
from app.db import crud

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ===============================
# SAFE TEMPLATE RENDER (ALL VERSIONS)
# ===============================
def render_template(
    request: Request,
    name: str,
    context: Optional[dict[str, Any]] = None,
):
    payload = {"request": request}
    if context:
        payload.update(context)

    try:
        return templates.TemplateResponse(request, name, payload)
    except TypeError:
        return templates.TemplateResponse(name, payload)


# ===============================
# ROUTES
# ===============================

@router.get("/")
def root():
    return RedirectResponse(url="/posts")


# ===============================
# LIST POSTS (FIXED)
# ===============================
@router.get("/posts")
def list_posts_page(
    request: Request,
    db: Session = Depends(get_db),
):
    # Get filters from URL
    platform = request.query_params.get("platform")
    status = request.query_params.get("status")
    search = request.query_params.get("search")

    # Fetch posts
    try:
        posts = crud.list_posts(
            db,
            platform=platform,
            status=status,
            search=search,
        )
    except AttributeError:
        # fallback if list_posts not implemented
        posts = crud.get_posts(db)

    filters = {
        "platform": platform or "",
        "status": status or "",
        "search": search or "",
    }

    return render_template(
        request,
        "posts_list.html",
        {
            "posts": posts,
            "filters": filters,
        },
    )


# ===============================
# CREATE POST
# ===============================
@router.get("/posts/new")
def create_post_page(request: Request):
    return render_template(request, "post_form.html", {"post": None})


@router.post("/posts/new")
def create_post(
    request: Request,
    platforms: str = Form(...),
    post_type: str = Form(...),
    caption: str = Form(""),
    hashtags: str = Form(""),
    media_path: str = Form(""),
    scheduled_datetime: str = Form(...),
    db: Session = Depends(get_db),
):
    from app.db.models import Post

    post = Post(
        post_id=f"POST-{int(datetime.utcnow().timestamp())}",
        platforms=[p.strip() for p in platforms.split(",")],
        post_type=post_type,
        caption=caption,
        hashtags=hashtags,
        media_path=media_path,
        scheduled_datetime=datetime.fromisoformat(scheduled_datetime),
    )

    crud.create_post(db, post)

    return RedirectResponse(url="/posts", status_code=303)


# ===============================
# VIEW POST
# ===============================
@router.get("/posts/{post_id}")
def post_detail(
    request: Request,
    post_id: int,
    db: Session = Depends(get_db),
):
    post = crud.get_post(db, post_id)

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return render_template(request, "post_detail.html", {"post": post})


# ===============================
# DELETE
# ===============================
@router.post("/posts/{post_id}/delete")
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = crud.get_post(db, post_id)
    if post:
        crud.delete_post(db, post)

    return RedirectResponse(url="/posts", status_code=303)


# ===============================
# RUN NOW
# ===============================
@router.post("/posts/{post_id}/run")
def run_post_now(post_id: int, db: Session = Depends(get_db)):
    service = PostService()  # ✅ FIXED

    post = crud.get_post_by_id(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    result = service.process_post(db, post, manual=True)  # ✅ pass db here

    return result


# ===============================
# HISTORY
# ===============================
@router.get("/history")
def history_page(
    request: Request,
    db: Session = Depends(get_db),
):
    history = crud.get_post_history(db)

    return render_template(
        request,
        "history.html",
        {"history": history},
    )