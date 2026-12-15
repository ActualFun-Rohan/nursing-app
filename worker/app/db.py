"""
Supabase admin client built on httpx + PostgREST.

Why not supabase-py: supabase-py rejects the newer sb_secret_* service keys
with "Invalid API key" even though Supabase's REST API accepts them (verified:
same key returns 200 via httpx, 401 via supabase-py). This client talks to
PostgREST directly with apikey + Bearer headers and supports the small fluent
surface the worker needs (table/select/insert/update/eq/order/limit/single/execute).

Set SUPABASE_SERVICE_ROLE_KEY to either:
  - a legacy service_role JWT (eyJ...), or
  - a new secret key (sb_secret_...).
Both work as apikey/Bearer against PostgREST with the service role.
"""
from typing import Any, Iterable, Literal

import httpx
import structlog

from app.config import settings

logger = structlog.get_logger()


class PostgrestError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class _QueryBuilder:
    def __init__(
        self,
        client: "AdminClient",
        table: str,
        method: Literal["GET", "POST", "PATCH", "DELETE"] = "GET",
        select_columns: str = "*",
        columns: dict[str, Any] | None = None,
        count_pref: str | None = None,
    ):
        self._client = client
        self._table = table
        self._method = method
        self._select = select_columns
        self._columns = columns or {}
        self._eq: dict[str, Any] = {}
        self._order: tuple[str, str] | None = None
        self._limit: int | None = None
        self._single = False
        self._count_pref = count_pref

    def select(self, columns: str = "*", count: str | None = None) -> "_QueryBuilder":
        self._method = "GET"
        self._select = columns
        if count:
            self._count_pref = count
        return self

    def insert(self, rows: Any) -> "_QueryBuilder":
        self._method = "POST"
        self._columns = rows if isinstance(rows, list) else [rows]
        return self

    def update(self, values: dict[str, Any]) -> "_QueryBuilder":
        self._method = "PATCH"
        self._columns = values
        return self

    def delete(self) -> "_QueryBuilder":
        self._method = "DELETE"
        return self

    def eq(self, column: str, value: Any) -> "_QueryBuilder":
        self._eq[column] = value
        return self

    def order(self, column: str, desc: bool = False) -> "_QueryBuilder":
        self._order = (column, "desc" if desc else "asc")
        return self

    def limit(self, n: int) -> "_QueryBuilder":
        self._limit = n
        return self

    def single(self) -> "_QueryBuilder":
        self._single = True
        self._limit = 1
        return self

    def execute(self) -> "_ExecuteResult":
        return self._client._run(self)

    # Allow chaining .data/.error access after execute via result object.
    @property
    def data(self):  # pragma: no cover - convenience, not used in chain
        raise AttributeError("Call .execute() first")

    @property
    def error(self):
        raise AttributeError("Call .execute() first")


class _ExecuteResult:
    def __init__(self, data: Any, error: PostgrestError | None, count: int | None = None):
        self.data = data
        self.error = error
        self.count = count

    def __bool__(self) -> bool:
        # Truthy when there is data and no error, mirroring common usage.
        return self.error is None and bool(self.data)


class AdminClient:
    def __init__(self, url: str, key: str, timeout: float = 30.0):
        self._url = url.rstrip("/")
        self._key = key
        self._timeout = timeout
        self._http = httpx.Client(timeout=timeout)

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self._key,
            "Authorization": f"Bearer {self._key}",
            "Accept": "application/json",
        }

    def table(self, name: str) -> _QueryBuilder:
        return _QueryBuilder(self, name, method="GET")

    def _run(self, q: _QueryBuilder) -> _ExecuteResult:
        url = f"{self._url}/rest/v1/{q._table}"
        request_headers = self._headers()
        request_params: dict[str, Any] = {}

        if q._method == "GET":
            request_params["select"] = q._select
            for col, val in q._eq.items():
                request_params[col] = f"eq.{val}"
            if q._order:
                col, direction = q._order
                request_params["order"] = f"{col}.{direction}"
            if q._limit is not None:
                request_params["limit"] = str(q._limit)
            if q._count_pref:
                request_headers["Prefer"] = f"count={q._count_pref}"
            resp = self._http.get(url, params=request_params, headers=request_headers)
        elif q._method == "POST":
            request_params["select"] = q._select  # return inserted rows
            for col, val in q._eq.items():
                request_params[col] = f"eq.{val}"
            resp = self._http.post(
                url, params=request_params, headers={**request_headers, "Prefer": "return=representation"}, json=q._columns
            )
        elif q._method == "PATCH":
            for col, val in q._eq.items():
                request_params[col] = f"eq.{val}"
            if q._order:
                col, direction = q._order
                request_params["order"] = f"{col}.{direction}"
            if q._limit is not None:
                request_params["limit"] = str(q._limit)
            resp = self._http.patch(
                url,
                params=request_params,
                headers={**request_headers, "Prefer": "return=representation"},
                json=q._columns,
            )
        else:  # DELETE
            for col, val in q._eq.items():
                request_params[col] = f"eq.{val}"
            if q._order:
                col, direction = q._order
                request_params["order"] = f"{col}.{direction}"
            if q._limit is not None:
                request_params["limit"] = str(q._limit)
            resp = self._http.delete(url, params=request_params, headers=request_headers)

        if resp.status_code >= 400:
            logger.error("postgrest_error", table=q._table, status=resp.status_code, body=resp.text[:500])
            return _ExecuteResult(None, PostgrestError(resp.text, resp.status_code))

        try:
            data = resp.json()
        except Exception:
            data = []

        # single() expects an object, not a list
        if q._single and isinstance(data, list):
            data = data[0] if data else None

        return _ExecuteResult(data, None)


_supabase_admin: AdminClient | None = None


def get_supabase_admin() -> AdminClient:
    global _supabase_admin
    if _supabase_admin is None:
        key = settings.normalized_service_role_key
        url = settings.normalized_supabase_url
        if not key:
            raise ValueError("SUPABASE_SERVICE_ROLE_KEY is empty")
        _supabase_admin = AdminClient(url, key)
        logger.info("supabase_admin_initialized", url=url, auth_mode="httpx_postgrest")
    return _supabase_admin