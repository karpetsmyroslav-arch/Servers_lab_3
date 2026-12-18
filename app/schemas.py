"""Схеми marshmallow: перевірка вхідних даних і серіалізація відповідей.

Вхідні схеми після перевірки повертають не словник, а незмінний DTO
(dataclass). Далі по застосунку передаються лише перевірені DTO.
"""

from dataclasses import dataclass
from decimal import Decimal

from marshmallow import (
    EXCLUDE,
    Schema,
    ValidationError,
    fields,
    post_load,
    validate,
    validates_schema,
)

from app.models import NAME_LENGTH

MAX_ID = 2**31 - 1  # межа типу INTEGER у PostgreSQL
MAX_AMOUNT = Decimal("1000000000")
CENT = Decimal("0.01")
FILTER_REQUIRED_MESSAGE = (
    "At least one query parameter ('user_id' or 'category_id') "
    "is required for filtration"
)


# --- DTO ---------------------------------------------------------------------


@dataclass(frozen=True)
class NewName:
    name: str


@dataclass(frozen=True)
class NewRecord:
    user_id: int
    category_id: int
    amount: Decimal


@dataclass(frozen=True)
class Deposit:
    amount: Decimal


@dataclass(frozen=True)
class RecordFilter:
    user_id: int | None
    category_id: int | None


# --- Поля --------------------------------------------------------------------


class TrimmedString(fields.String):
    """Рядок без пробілів по краях."""

    def _deserialize(self, value, attr, data, **kwargs):
        return super()._deserialize(value, attr, data, **kwargs).strip()


class Amount(fields.Decimal):
    """Грошова сума: від 0.01 до MAX_AMOUNT, не більше двох знаків після коми.

    Приймається числом або рядком. Округлення не відбувається: 1.999 - помилка.
    """

    def __init__(self, **kwargs):
        super().__init__(allow_nan=False, as_string=True, **kwargs)

    def _deserialize(self, value, attr, data, **kwargs):
        amount = super()._deserialize(value, attr, data, **kwargs)
        if not CENT <= amount <= MAX_AMOUNT:
            raise ValidationError(f"Must be between {CENT} and {MAX_AMOUNT}.")
        if amount != amount.quantize(CENT):
            raise ValidationError("Must have at most 2 decimal places.")
        return amount.quantize(CENT)


def Id(**kwargs):  # noqa: N802 - фабрика поля, використовується як клас
    """Ідентифікатор: додатне ціле, що вміщується в INTEGER."""
    return fields.Integer(validate=validate.Range(min=1, max=MAX_ID), **kwargs)


def Name():  # noqa: N802
    return TrimmedString(
        required=True, validate=validate.Length(min=1, max=NAME_LENGTH)
    )


# --- Вхідні схеми ------------------------------------------------------------


class NameSchema(Schema):
    """Тіло POST /user і POST /category."""

    name = Name()

    @post_load
    def to_dto(self, data, **kwargs):
        return NewName(**data)


class NewRecordSchema(Schema):
    """Тіло POST /record. strict: рядок "1" не приймається як id."""

    user_id = Id(required=True, strict=True)
    category_id = Id(required=True, strict=True)
    amount = Amount(required=True)

    @post_load
    def to_dto(self, data, **kwargs):
        return NewRecord(**data)


class DepositSchema(Schema):
    """Тіло POST /user/<id>/account/deposit."""

    amount = Amount(required=True)

    @post_load
    def to_dto(self, data, **kwargs):
        return Deposit(**data)


class RecordFilterSchema(Schema):
    """Query-параметри GET /record. Невідомі параметри ігноруються."""

    class Meta:
        unknown = EXCLUDE

    user_id = Id(load_default=None)
    category_id = Id(load_default=None)

    @validates_schema
    def require_any_filter(self, data, **kwargs):
        if data["user_id"] is None and data["category_id"] is None:
            raise ValidationError(FILTER_REQUIRED_MESSAGE)

    @post_load
    def to_dto(self, data, **kwargs):
        return RecordFilter(**data)


# --- Вихідні схеми -----------------------------------------------------------


class UserSchema(Schema):
    id = fields.Integer()
    name = fields.String()


class CategorySchema(Schema):
    id = fields.Integer()
    name = fields.String()


class AccountSchema(Schema):
    # Суми віддаються рядком, щоб клієнт не втратив точність на float
    id = fields.Integer()
    user_id = fields.Integer()
    balance = fields.Decimal(as_string=True)


class RecordSchema(Schema):
    id = fields.Integer()
    user_id = fields.Integer()
    category_id = fields.Integer()
    created_at = fields.DateTime(format="iso")
    amount = fields.Decimal(as_string=True)


class CreatedRecordSchema(RecordSchema):
    """Відповідь POST /record: запис і залишок на рахунку після списання."""

    remaining_balance = fields.Decimal(as_string=True, attribute="user.account.balance")
