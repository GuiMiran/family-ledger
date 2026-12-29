# @spectra US-011
# @spectra OP-009
"""Authenticated manual review of unrecognized products; no external calls."""
import uuid
from typing import Literal

from fastapi import Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.orm import Session

from app.application.product_reviews import (
    ReviewConflict, ReviewNotFound, clean_name, list_reviews, resolve_review, search_products,
)
from app.core.auth import current_family
from app.infrastructure.db.orm import Family


class NewProduct(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(max_length=200)
    unit: Literal["unit", "kg", "l"]

    @field_validator("name")
    @classmethod
    def usable_name(cls, value):
        value = clean_name(value)
        if not value or not value.isprintable():
            raise ValueError("Product name must contain visible text")
        return value


class ReviewAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: uuid.UUID | None = None
    new_product: NewProduct | None = None

    @model_validator(mode="after")
    def exactly_one(self):
        if (self.product_id is None) == (self.new_product is None):
            raise ValueError("Send either product_id or new_product")
        return self


def install_product_review_routes(api, database):
    def require_family(session, family_id):
        if session.get(Family, family_id) is None:
            raise HTTPException(403, "Family is not provisioned")

    @api.get("/api/v1/product-reviews")
    def reviews(family_id: uuid.UUID = Depends(current_family), session: Session = Depends(database),
                limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0)):
        require_family(session, family_id)
        return list_reviews(session, family_id, limit, offset)

    @api.get("/api/v1/products")
    def products(family_id: uuid.UUID = Depends(current_family), session: Session = Depends(database),
                 q: str = Query(default="", max_length=200), limit: int = Query(default=20, ge=1, le=50)):
        require_family(session, family_id)
        return {"items": search_products(session, family_id, q, limit)}

    @api.post("/api/v1/product-reviews/{review_id}/resolve")
    def resolve(review_id: uuid.UUID, body: ReviewAnswer, family_id: uuid.UUID = Depends(current_family),
                session: Session = Depends(database)):
        try:
            with session.begin():
                require_family(session, family_id)
                new = body.new_product
                return resolve_review(session, family_id, review_id, product_id=body.product_id,
                                      new_name=new.name if new else None, new_unit=new.unit if new else "unit")
        except ReviewNotFound:
            raise HTTPException(404, "Review or product not found") from None
        except ReviewConflict:
            raise HTTPException(409, "This review was already resolved with another product") from None
