# app/constants/role_permissions.py

from app.constants.roles import UserRole
from app.constants.permissions import *

ROLE_PERMISSIONS = {
    UserRole.SUPER_ADMIN: {
        ADMIN_ALL,
        KYC_APPROVE,
        KYC_STATUS_VIEW,
        CUSTOMER_VIEW,
        ASTROLOGER_VIEW,
        WITHDRAWAL_MANAGE,
        COUPON_MANAGE,
        COSMIC_MANAGE,
        SESSION_VIEW,
        REVENUE_VIEW,
        WALLET_VIEW,
        BANNER_VIEW,
    AGORA_CONFIG_VIEW,
    AGORA_CONFIG_CREATE,
    AGORA_CONFIG_UPDATE,
    AGORA_CONFIG_DELETE,


    },

    UserRole.KYC_ADMIN: {
        KYC_APPROVE,
        KYC_STATUS_VIEW,
        SESSION_VIEW,
        ASTROLOGER_VIEW,
CUSTOMER_VIEW,
    },

    UserRole.OPS_ADMIN: {
        KYC_APPROVE,
        KYC_STATUS_VIEW,
        CUSTOMER_VIEW,
        ASTROLOGER_VIEW,
        WITHDRAWAL_MANAGE,
        COUPON_MANAGE,
        BANNER_VIEW,
        AGORA_CONFIG_VIEW,
        WALLET_VIEW,
SESSION_VIEW

    },
}
