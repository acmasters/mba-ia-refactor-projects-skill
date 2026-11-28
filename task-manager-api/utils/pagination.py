from dataclasses import dataclass

MAX_PER_PAGE = 100
DEFAULT_PER_PAGE = 20


@dataclass(frozen=True)
class Pagination:
    limit: int
    offset: int


def parse_pagination(args):
    """Retorna None quando nenhum parâmetro é informado, preservando a listagem completa."""
    page_raw, per_page_raw = args.get("page"), args.get("per_page")
    if page_raw is None and per_page_raw is None:
        return None
    try:
        page = int(page_raw if page_raw is not None else 1)
        per_page = int(per_page_raw if per_page_raw is not None else DEFAULT_PER_PAGE)
    except ValueError:
        raise ValueError("Parâmetros de paginação inválidos") from None
    if page < 1 or per_page < 1:
        raise ValueError("Parâmetros de paginação inválidos")
    per_page = min(per_page, MAX_PER_PAGE)
    return Pagination(limit=per_page, offset=(page - 1) * per_page)


def paginate(statement, pagination):
    if pagination is None:
        return statement
    return statement.limit(pagination.limit).offset(pagination.offset)
