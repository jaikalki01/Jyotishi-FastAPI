from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class SkillBase(BaseModel):
    name: str
    displayOrder: Optional[int] = None
    isActive: Optional[bool] = True
    isDelete: Optional[bool] = False

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    displayOrder: Optional[int] = None
    isActive: Optional[bool] = None
    isDelete: Optional[bool] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class SkillResponse(SkillBase):
    id: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
