from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class UserDeviceDetailBase(BaseModel):
    appId: str
    deviceId: Optional[str]
    fcmToken: Optional[str]
    deviceLocation: Optional[str]
    deviceManufacturer: Optional[str]
    deviceModel: Optional[str]
    appVersion: Optional[str]
    isActive: Optional[bool] = True
    isDelete: Optional[bool] = False

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserDeviceDetailCreate(UserDeviceDetailBase):
    id: str  # same as user id

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserDeviceDetailUpdate(BaseModel):
    appId: Optional[str]
    deviceId: Optional[str]
    fcmToken: Optional[str]
    deviceLocation: Optional[str]
    deviceManufacturer: Optional[str]
    deviceModel: Optional[str]
    appVersion: Optional[str]
    isActive: Optional[bool]
    isDelete: Optional[bool]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )


class UserDeviceDetailResponse(UserDeviceDetailBase):
    id: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True
    )
