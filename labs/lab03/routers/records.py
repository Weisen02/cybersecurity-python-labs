from fastapi import APIRouter, HTTPException, Query, status
from typing import List, Optional, Literal
import sqlite3
from labs.lab03 import repository, schemas

router = APIRouter(prefix="/records", tags=["Records"])


def check_category_exists(category_id: int):
    categories = repository.get_categories()
    if not any(c["id"] == category_id for c in categories):
        raise HTTPException(status_code=404, detail="Категорію не знайдено")


@router.get("", response_model=List[schemas.RecordRead])
def get_records(
    category_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[Literal["new", "in_progress", "done"]] = Query(
        None, alias="status"
    ),
    min_value: Optional[int] = Query(None, ge=0),
    q: Optional[str] = Query(None, min_length=1, max_length=120),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    if category_id:
        categories = repository.get_categories()
        if not any(c["id"] == category_id for c in categories):
            return []

    return repository.get_records(
        category_id, status_filter, min_value, q, limit, offset
    )


@router.get("/{record_id}", response_model=schemas.RecordRead)
def get_record(record_id: int):
    record = repository.get_record(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    return record


@router.post("", response_model=schemas.RecordRead, status_code=status.HTTP_201_CREATED)
def create_record(record: schemas.RecordCreate):
    check_category_exists(record.category_id)
    try:
        return repository.create_record(record.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Дублікат code")


@router.put("/{record_id}", response_model=schemas.RecordRead)
def update_record(record_id: int, record: schemas.RecordReplace):
    check_category_exists(record.category_id)
    try:
        updated = repository.update_record(record_id, record.model_dump())
        if not updated:
            raise HTTPException(status_code=404, detail="Запис не знайдено")
        return updated
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Дублікат code")


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(record_id: int):
    if not repository.delete_record(record_id):
        raise HTTPException(status_code=404, detail="Запис не знайдено")


@router.post(
    "/bulk",
    response_model=List[schemas.RecordRead],
    status_code=status.HTTP_201_CREATED,
)
def bulk_create(records: List[schemas.RecordCreate]):
    if not (1 <= len(records) <= 100):
        raise HTTPException(
            status_code=422, detail="Пакет має містити від 1 до 100 записів"
        )

    for record in records:
        check_category_exists(record.category_id)

    try:
        return repository.bulk_create_records([r.model_dump() for r in records])
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Дублікат code у пакеті або базі")
