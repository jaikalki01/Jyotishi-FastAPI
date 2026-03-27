from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class LanguageBase(BaseModel):
    languageName: str
    languageCode: Optional[str] = None
    language_sign: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class LanguageCreate(LanguageBase):
    pass


class LanguageUpdate(BaseModel):
    languageName: Optional[str] = None
    languageCode: Optional[str] = None
    language_sign: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class LanguageResponse(LanguageBase):
    id: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
