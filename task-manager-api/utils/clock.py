from datetime import datetime, timezone


def utc_now():
    """Data/hora UTC sem fuso, no mesmo formato naive que as colunas já armazenam."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
