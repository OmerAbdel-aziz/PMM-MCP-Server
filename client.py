import xmlrpc.client
from functools import cached_property

from dotenv import load_dotenv
from exceptions import AuthError, NotFoundError, OdooError
import os


load_dotenv()


class TimeoutTransport(xmlrpc.client.Transport):
    """Transport that honours a socket timeout for XML-RPC calls."""
    def __init__(self, timeout=None, *args, **kwargs):
        self._timeout = timeout
        super().__init__(*args, **kwargs)

    def make_connection(self, host):
        conn = super().make_connection(host)
        if self._timeout is not None:
            conn.timeout = self._timeout
        return conn

_DEFAULT_LIMIT = int(os.getenv("ODOO_DEFAULT_LIMIT", "50"))
_MAX_RETRIES = int(os.getenv("ODOO_MAX_RETRIES", "3"))


def _resolve_credentials() -> tuple[str, str, str, str, int]:
    url = os.getenv("ODOO_URL")
    db = os.getenv("ODOO_DB")
    if not url or not db:
        raise AuthError("ODOO_URL and ODOO_DB environment variables are required")

    api_key = os.getenv("ODOO_API_KEY")
    username = os.getenv("ODOO_USERNAME")
    password = os.getenv("ODOO_PASSWORD")

    if api_key:
        if not username:
            raise AuthError("ODOO_USERNAME is required when using ODOO_API_KEY")
        resolved_password = api_key
    elif username and password:
        resolved_password = password
    else:
        raise AuthError("No valid Odoo credentials found in environment")

    timeout = int(os.getenv("ODOO_TIMEOUT", "30"))
    return url, db, username, resolved_password, timeout




"""
This Class Should be a proxy for the actual Odoo instance,a wrapper around Odoo’s XML-RPC API so the MCP client can doesn't talk with the API directly
"""
class OdooClient:

    def __init__(self, user_name:str, password: str, db: str, url:str, timeout: int):
        self.user_name = user_name
        self.password = password
        self.db = db
        self.url = url.rstrip("/")
        self.timeout = timeout
        self._uid : int | None = None


    #builds a remote object for an XML-RPC server. one for each endpoint
    @cached_property
    def _common(self) -> xmlrpc.client.ServerProxy:
        return xmlrpc.client.ServerProxy(
            f"{self.url}/xmlrpc/2/common",
            allow_none=True,
            transport=TimeoutTransport(self.timeout),
        )

    @cached_property
    def _models(self) -> xmlrpc.client.ServerProxy:
        return xmlrpc.client.ServerProxy(
            f"{self.url}/xmlrpc/2/object",
            allow_none=True,
            transport=TimeoutTransport(self.timeout),
        )



    def authenticate(self) -> int:
        import time
        last_exception = None
        for attempt in range(_MAX_RETRIES):
            try:
                uid = self._common.authenticate(self.db, self.user_name, self.password, {})
                if not uid:
                    raise AuthError(f"Authentication failed for user '{self.user_name}'")
                self._uid = uid
                return uid
            except Exception as e:
                last_exception = e
                if attempt < _MAX_RETRIES - 1:
                    time.sleep(0.5 * (2 ** attempt))
        raise last_exception

    @property
    def uid(self) -> int:
        if self._uid is None:
            self._uid = self.authenticate()
        return self._uid
    


    """Core wrapper around execute_kw. Raises OdooError on XML-RPC fault."""
    def execute(
        self,
        model: str,
        method: str,
        args: list | None = None,
        kwargs: dict | None = None,
    ):
       
        try:
            return self._models.execute_kw(
                self.db, self.uid, self.password,
                model, method, args or [], kwargs or {},
            )
        except xmlrpc.client.Fault as e:
            raise OdooError(
                f"Odoo XML-RPC fault on {model}.{method}: {e.faultString}"
            ) from e
        
    """
    wrapper around Odoo ORM search method.
    It finds records that match filters and returns only their IDs

    all the methods below are wrappers for Odoo ORM methods 
    """
    def search(
        self,
        model: str,
        domain: list | None = None,
        limit: int | None = None,
        offset: int = 0,
        order: str | None = None,
    ) -> list[int]:
        kwargs: dict = {}
        if limit is not None:
            kwargs["limit"] = limit
        if offset:
            kwargs["offset"] = offset
        if order:
            kwargs["order"] = order
        return self.execute(model, "search", [domain or []], kwargs)
    

    def read(
        self,
        model: str,
        ids: list[int],
        fields: list[str] | None = None,
    ) -> list[dict]:
        kwargs: dict = {}
        if fields:
            kwargs["fields"] = fields
        return self.execute(model, "read", [ids], kwargs)

    def search_read(
        self,
        model: str,
        domain: list | None = None,
        fields: list[str] | None = None,
        limit: int | None = None,
        offset: int = 0,
        order: str | None = None,
    ) -> list[dict]:
        kwargs: dict = {}
        if fields:
            kwargs["fields"] = fields
        if limit is not None:
            kwargs["limit"] = limit
        if offset:
            kwargs["offset"] = offset
        if order:
            kwargs["order"] = order
        return self.execute(model, "search_read", [domain or []], kwargs)

    def create(self, model: str, values: dict) -> int:
        return self.execute(model, "create", [values])

    def write(self, model: str, ids: list[int], values: dict) -> bool:
        return self.execute(model, "write", [ids, values])

    def unlink(self, model: str, ids: list[int]) -> bool:
        return self.execute(model, "unlink", [ids])

    def fields_get(
        self,
        model: str,
        attributes: list[str] | None = None,
    ) -> dict:
        kwargs: dict = {}
        if attributes:
            kwargs["attributes"] = attributes
        return self.execute(model, "fields_get", [], kwargs)

    def call(
        self,
        model: str,
        method: str,
        args: list | None = None,
        kwargs: dict | None = None,
    ):
        return self.execute(model, method, args, kwargs)

    def ensure_record_exists(self, model: str, record_id: int) -> None:
        """Verify a record exists, raising NotFoundError if it doesn't."""
        result = self.search(model, [["id", "=", record_id]], limit=1)
        if not result:
            raise NotFoundError(f"{model} record with id {record_id} not found")
        




_client: OdooClient | None = None


def get_client() -> OdooClient:
    global _client
    if _client is None:
        url, db, username, password, timeout = _resolve_credentials()
        _client = OdooClient(user_name=username, password=password, db=db, url=url, timeout=timeout)
    return _client  