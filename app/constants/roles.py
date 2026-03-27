# app/constants/roles.py
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    KYC_ADMIN = "KYC_ADMIN"
    OPS_ADMIN = "OPS_ADMIN"

    CUSTOMER = "customer"
    ASTROLOGER = "astrologer"
