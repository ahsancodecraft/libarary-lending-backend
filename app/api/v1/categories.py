from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.deps import (
    CurrentUser,
    InMemoryCatalogStore,
    get_current_user,
    get_store,
    require_admin,
)
from app.schemas.book import CategoryCreateRequest, CategoryResponse

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: CategoryCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    store: InMemoryCatalogStore = Depends(get_store),
) -> dict[str, object]:
    require_admin(current_user)

    for category in store.categories.values():
        if str(category["name"]).lower() == payload.name.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category already exists",
            )

    cat_id = store._cat_id
    store._cat_id += 1
    category_record: dict[str, object] = {
        "id": cat_id,
        "name": payload.name,
        "description": payload.description,
    }
    store.categories[cat_id] = category_record
    return category_record