import asyncio
import os
from pathlib import Path

from  config.project_context import load_project_context


class ValidationRunner:
    @staticmethod
    async def run_odoo_validation(module_path: str) -> dict:
        results = {"passed": True, "errors": [], "warnings": []}

        manifest = Path(module_path) / "__manifest__.py"
        if not manifest.exists():
            results["errors"].append("Missing __manifest__.py")
            results["passed"] = False
            return results

        try:
            proc = await asyncio.create_subprocess_exec(
                "pylint", "--load-plugins=pylint_odoo", module_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            if proc.returncode != 0:
                results["passed"] = False
                results["errors"].append(stdout.decode())
        except FileNotFoundError:
            results["warnings"].append("pylint-odoo not installed, skipping Odoo lint")

        return results

    @staticmethod
    async def run_web_validation(root_path: str, tech_stack: list[str]) -> dict:
        results = {"passed": True, "errors": [], "warnings": []}

        tech_lower = [t.lower() for t in tech_stack]

        if "eslint" in tech_lower or any(t in tech_lower for t in ["javascript", "typescript", "react", "vue"]):
            try:
                proc = await asyncio.create_subprocess_exec(
                    "npx", "eslint", root_path,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
                if proc.returncode != 0:
                    results["passed"] = False
                    errors = stdout.decode()
                    if errors.strip():
                        results["errors"].append(errors)
            except FileNotFoundError:
                results["warnings"].append("npx/eslint not available, skipping JS lint")

        return results

    @staticmethod
    async def run_validation(project_id: int, code_path: str, skill_hint: str | None = None) -> dict:
        context = load_project_context(project_id, skill_hint=skill_hint)

        if context.target_stack == "odoo":
            return await ValidationRunner.run_odoo_validation(code_path)
        elif context.target_stack in ("web", "hybrid"):
            return await ValidationRunner.run_web_validation(code_path, context.tech_stack)

        return {"passed": True, "message": f"No validation rules for project type '{context.target_stack}'"}


def validate_code(
    project_id: int,
    code_path: str,
    dry_run: bool = True,
    skill_hint: str | None = None,
) -> dict:
    """Run project-type-appropriate validation on a code path (Odoo module or web app). Use dry_run=True to preview without executing."""
    import asyncio as _asyncio
    if dry_run:
        context = load_project_context(project_id, skill_hint=skill_hint)
        rules = []
        if context.target_stack == "odoo":
            rules = ["check __manifest__.py", "pylint-odoo (if installed)"]
        elif context.target_stack in ("web", "hybrid"):
            rules = [f"eslint for {', '.join(context.tech_stack)}" if context.tech_stack else "eslint"]
        return {
            "dry_run": True,
            "project_type": context.target_stack,
            "validations": rules,
            "message": "Run with dry_run=False to execute",
        }
    return _asyncio.run(ValidationRunner.run_validation(project_id, code_path, skill_hint=skill_hint))


def run_tests(
    project_id: int,
    test_path: str | None = None,
    framework: str | None = None,
    skill_hint: str | None = None,
) -> dict:
    """Run tests for a project. Detects framework from context or explicit framework param. Supported: pytest (odoo/web), npm test (web)."""
    import asyncio as _asyncio
    import subprocess as _subprocess
    context = load_project_context(project_id, skill_hint=skill_hint)

    resolved_framework = framework or ("pytest" if context.target_stack == "odoo" else "npm")

    try:
        if resolved_framework == "pytest":
            target = test_path or "."
            proc = _subprocess.run(
                ["python", "-m", "pytest", target, "-x", "--tb=short"],
                capture_output=True, text=True, timeout=120,
            )
        elif resolved_framework == "npm":
            target = test_path or "."
            proc = _subprocess.run(
                ["npm", "test", "--prefix", target],
                capture_output=True, text=True, timeout=120,
            )
        else:
            return {"passed": False, "error": f"Unknown test framework: {resolved_framework}"}

        return {
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-2000:] if len(proc.stdout) > 2000 else proc.stdout,
            "stderr": proc.stderr[-2000:] if len(proc.stderr) > 2000 else proc.stderr,
        }
    except _subprocess.TimeoutExpired:
        return {"passed": False, "error": "Test execution timed out after 120s"}
    except FileNotFoundError:
        return {"passed": False, "error": f"'{resolved_framework}' not found. Is it installed?"}


def register(mcp=None) -> None:
    from  tools.registry import tool_registry
    tool_registry.register("validate_code", validate_code, project_types=["odoo", "web", "hybrid"])
    tool_registry.register("run_tests", run_tests, project_types=["odoo", "web", "hybrid"])
    if mcp is not None:
        mcp.tool()(validate_code)
        mcp.tool()(run_tests)
