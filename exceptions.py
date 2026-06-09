class OdooMCPError(Exception):
    """Base exception for all Odoo MCP errors."""


class AuthError(OdooMCPError):
    """Authentication or authorization failure."""


class NotFoundError(OdooMCPError):
    """Requested Odoo record does not exist."""


class OdooError(OdooMCPError):
    """Generic Odoo business logic or XML-RPC fault."""


class ValidationError(OdooMCPError):
    """Input validation failed before making the Odoo call."""