import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.user import User
from app.schemas.category import (
    CategoryArchiveUpdate,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.services.category_service import CategoryService

router = APIRouter(
    prefix="/categories",
    tags=["categories"],
    dependencies=[Depends(verify_csrf)],
)


@router.get("", response_model=list[CategoryResponse])
async def list_categories(
    include_archived: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CategoryResponse]:
    categories = await CategoryService(db).list_categories(user.id, include_archived)
    return [CategoryResponse.from_category(category) for category in categories]


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: CategoryCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    category = await CategoryService(db).create(
        user.id,
        name=payload.name,
        category_type=payload.type,
        color=payload.color,
        icon=payload.icon,
    )
    return CategoryResponse.from_category(category)


@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    category = await CategoryService(db).update(
        user.id,
        category_id,
        payload.model_dump(exclude_unset=True, exclude_none=True),
    )
    return CategoryResponse.from_category(category)


@router.patch("/{category_id}/archive", response_model=CategoryResponse)
async def archive_category(
    category_id: uuid.UUID,
    payload: CategoryArchiveUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    category = await CategoryService(db).set_archived(user.id, category_id, payload.is_archived)
    return CategoryResponse.from_category(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await CategoryService(db).delete(user.id, category_id)
