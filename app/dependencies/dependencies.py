from fastapi import HTTPException, Query


def get_pagination(
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=10, ge=1, le=100)
):
    return {
        'cursor': cursor,
        'limit': limit
    }


def get_sorting(sort: str | None = None):
    if sort is None:
        return {'sort_by': None, 'desc': False}

    desc = sort.startswith('-')
    sort_by = sort[1:].lower() if desc else sort.lower()

    if sort_by not in {'price', 'title', 'id'}:
        raise HTTPException(status_code=400, detail="Invalid sort key.")

    return {'sort_by': sort_by, 'desc': desc}
