from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class CategoryBase(BaseModel):
    name: str
    isActive: Optional[bool] = True

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    isActive: Optional[bool] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class CategoryResponse(CategoryBase):
    id: int
    isDelete: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
