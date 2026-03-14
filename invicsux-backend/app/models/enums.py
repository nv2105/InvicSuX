from enum import Enum


class UserStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'
    LOCKED = 'LOCKED'


class WarehouseStatus(str, Enum):
    ACTIVE = 'ACTIVE'
    INACTIVE = 'INACTIVE'


class PermissionAction(str, Enum):
    VIEW = 'VIEW'
    CREATE = 'CREATE'
    UPDATE = 'UPDATE'
    DELETE = 'DELETE'
    VALIDATE = 'VALIDATE'
    CANCEL = 'CANCEL'
    PRINT = 'PRINT'
    MANAGE = 'MANAGE'


class LocationType(str, Enum):
    ZONE = 'ZONE'
    ROOM = 'ROOM'
    RACK = 'RACK'
    BIN = 'BIN'
    STAGING = 'STAGING'
    FLOOR = 'FLOOR'


class DocumentStatus(str, Enum):
    DRAFT = 'DRAFT'
    WAITING = 'WAITING'
    READY = 'READY'
    DONE = 'DONE'
    CANCELED = 'CANCELED'


class OtpPurpose(str, Enum):
    PASSWORD_RESET = 'PASSWORD_RESET'


class ContactType(str, Enum):
    SUPPLIER = 'SUPPLIER'
    CUSTOMER = 'CUSTOMER'
    OTHER = 'OTHER'


class StockMovementType(str, Enum):
    RECEIPT = 'RECEIPT'
    DELIVERY = 'DELIVERY'
    TRANSFER_OUT = 'TRANSFER_OUT'
    TRANSFER_IN = 'TRANSFER_IN'
    ADJUSTMENT_GAIN = 'ADJUSTMENT_GAIN'
    ADJUSTMENT_LOSS = 'ADJUSTMENT_LOSS'


class StockDocumentType(str, Enum):
    RECEIPT = 'RECEIPT'
    DELIVERY = 'DELIVERY'
    TRANSFER = 'TRANSFER'
    ADJUSTMENT = 'ADJUSTMENT'
