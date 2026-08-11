import uuid


def generate_id() -> uuid.UUID:
    return uuid.uuid4()


def parse_id(value: str | uuid.UUID | None) -> uuid.UUID | None:
    if value is None:
        return None
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError):
        return None


def is_valid_id(value: str | uuid.UUID | None) -> bool:
    return parse_id(value) is not None
