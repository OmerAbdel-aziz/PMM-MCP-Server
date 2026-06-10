import base64
import logging

from fastmcp import FastMCP

from client import get_client
from exceptions import NotFoundError, ValidationError
from tools.projects import _normalize_record

logger = logging.getLogger(__name__)

_ATTACHMENT_FIELDS = [
    "id", "name", "mimetype", "file_size", "create_date",
    "create_uid", "write_date", "write_uid", "res_model", "res_id",
]


def list_attachments(task_id: int, limit: int = 20, skill_hint: str | None = None) -> list[dict]:
    """List attachments on a task. Returns metadata only, no file content."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    records = client.search_read(
        "ir.attachment",
        domain=[("res_model", "=", "project.task"), ("res_id", "=", task_id)],
        fields=_ATTACHMENT_FIELDS,
        limit=limit,
        order="create_date desc",
    )
    return [_normalize_record(r) for r in records]


def attach_file_to_task(
    task_id: int,
    filename: str,
    content_base64: str,
    mimetype: str = "application/octet-stream",
    skill_hint: str | None = None,
) -> dict:
    """Attach a file to a task. content_base64 should be a base64-encoded string of the file content."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)

    # Validate base64 and compute expected decoded size
    try:
        decoded = base64.b64decode(content_base64, validate=True)
        expected_size = len(decoded)
    except Exception as e:
        raise ValidationError(f"Invalid base64 content: {e}")

    logger.info(
        "Attaching file '%s' to task %s: base64_length=%s expected_size=%s",
        filename, task_id, len(content_base64), expected_size,
    )

    values = {
        "name": filename,
        "datas": content_base64,
        "mimetype": mimetype,
        "res_model": "project.task",
        "res_id": task_id,
    }
    attachment_id = client.create("ir.attachment", values)

    # Verify the attachment was stored correctly
    attachments = client.read("ir.attachment", [attachment_id], fields=["file_size"])
    if attachments:
        actual_size = attachments[0].get("file_size", 0)
        if actual_size != expected_size:
            logger.error(
                "Attachment size mismatch for '%s': expected %s, got %s",
                filename, expected_size, actual_size,
            )
            # Delete the corrupted attachment so it doesn't persist
            try:
                client.unlink("ir.attachment", [attachment_id])
            except Exception:
                pass
            raise ValidationError(
                f"Attachment upload failed: size mismatch (expected {expected_size} bytes, "
                f"got {actual_size} bytes). The file may have been truncated during transmission."
            )

    return {
        "attachment_id": attachment_id,
        "filename": filename,
        "task_id": task_id,
        "success": True,
        "file_size": expected_size,
    }


def post_chatter_message(
    task_id: int,
    body: str,
    message_type: str = "comment",
    skill_hint: str | None = None,
) -> dict:
    """Post a message to a task's chatter. message_type can be 'comment' or 'note'."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    valid_types = {"comment", "note"}
    if message_type not in valid_types:
        from  exceptions import ValidationError
        raise ValidationError(f"message_type must be one of {valid_types}, got '{message_type}'")
    message_id = client.call(
        "project.task",
        "message_post",
        args=[task_id],
        kwargs={"body": body, "message_type": message_type},
    )
    return {"message_id": message_id, "task_id": task_id, "success": True}


def read_chatter_messages(
    task_id: int,
    limit: int = 20,
    include_internal_notes: bool = True,
    skill_hint: str | None = None,
) -> list[dict]:
    """Read chatter messages from a task. Optionally include internal notes."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    domain = [("res_id", "=", task_id), ("model", "=", "project.task")]
    if not include_internal_notes:
        domain.append(("message_type", "!=", "notification"))
        domain = [("res_id", "=", task_id), ("model", "=", "project.task"), ("subtype_id", "!=", False)]

    messages_fields = [
        "id", "body", "subject", "message_type", "date",
        "author_id", "subtype_id",
    ]
    records = client.search_read(
        "mail.message",
        domain=domain,
        fields=messages_fields,
        limit=limit,
        order="date desc",
    )
    return [_normalize_record(r) for r in records]


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_attachments", list_attachments, project_types=["odoo", "hybrid"])
        tool_registry.register("attach_file_to_task", attach_file_to_task, project_types=["odoo", "hybrid"])
        tool_registry.register("post_chatter_message", post_chatter_message, project_types=["odoo", "hybrid"])
        tool_registry.register("read_chatter_messages", read_chatter_messages, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_attachments)
    mcp.tool()(attach_file_to_task)
    mcp.tool()(post_chatter_message)
    mcp.tool()(read_chatter_messages)