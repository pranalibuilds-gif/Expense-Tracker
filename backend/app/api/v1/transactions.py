import csv
import io
import uuid
from datetime import date
from decimal import Decimal
from math import ceil
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.transaction import TransactionType
from app.models.user import User
from app.schemas.transaction import (
    PaginatedTransactionResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.transaction_service import TransactionService

router = APIRouter(
    prefix="/transactions",
    tags=["transactions"],
    dependencies=[Depends(verify_csrf)],
)


def sanitize_csv_text(value: str | None) -> str:
    text = value or ""
    formula_prefixes = ("=", "+", "-", "@", "\t", "\r")
    if text.startswith(formula_prefixes) or text.lstrip(" \t\r\n").startswith(formula_prefixes):
        return f"'{text}"
    return text


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    payload: TransactionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    transaction = await TransactionService(db).create(
        user.id,
        transaction_type=payload.type,
        amount_rupees=payload.amount_rupees,
        category_id=payload.category_id,
        transaction_date=payload.transaction_date,
        title=payload.title,
        notes=payload.notes,
    )
    return TransactionResponse.from_transaction(transaction)


@router.get("", response_model=PaginatedTransactionResponse)
async def list_transactions(
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: uuid.UUID | None = None,
    transaction_type: Annotated[
        TransactionType | None,
        Query(alias="type"),
    ] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort_by: Literal["transaction_date", "amount_paise"] = "transaction_date",
    sort_order: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedTransactionResponse:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")

    transactions, total = await TransactionService(db).list_paginated(
        user.id,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        transaction_type=transaction_type,
        query=q,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return PaginatedTransactionResponse(
        items=[TransactionResponse.from_transaction(item) for item in transactions],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


@router.get("/export")
async def export_transactions(
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: uuid.UUID | None = None,
    transaction_type: Annotated[
        TransactionType | None,
        Query(alias="type"),
    ] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort_by: Literal["transaction_date", "amount_paise"] = "transaction_date",
    sort_order: Literal["asc", "desc"] = "desc",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")

    transactions = TransactionService(db).stream_for_export(
        user.id,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        transaction_type=transaction_type,
        query=q,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    async def csv_rows():
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "transaction_date",
                "type",
                "title",
                "category",
                "amount_rupees",
                "amount_paise",
                "notes",
            ]
        )
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)

        async for transaction in transactions:
            writer.writerow(
                [
                    transaction.transaction_date.isoformat(),
                    transaction.type.value,
                    sanitize_csv_text(transaction.title),
                    sanitize_csv_text(transaction.category.name),
                    f"{Decimal(transaction.amount_paise) / 100:.2f}",
                    transaction.amount_paise,
                    sanitize_csv_text(transaction.notes),
                ]
            )
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)

    filename = f"transactions_{date.today().isoformat()}.csv"
    return StreamingResponse(
        csv_rows(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    transaction = await TransactionService(db).get(user.id, transaction_id)
    return TransactionResponse.from_transaction(transaction)


@router.patch("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: uuid.UUID,
    payload: TransactionUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=422, detail="At least one field must be provided")
    transaction = await TransactionService(db).update(user.id, transaction_id, values)
    return TransactionResponse.from_transaction(transaction)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await TransactionService(db).delete(user.id, transaction_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
