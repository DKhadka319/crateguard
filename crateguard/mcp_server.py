"""crateguard as a plugin for AI assistants (an MCP server).

Add it to Claude Desktop, Claude Code, Cursor, VS Code Copilot or any MCP client, and the assistant
can check the Rust crates it is about to recommend, and get the safe replacement, before you see them.

Run:  crateguard-mcp                   (on your computer, for Claude, Cursor, VS Code)
      crateguard-mcp --http --port 8000 (as a web service at http://HOST:8000/mcp, for ChatGPT)
"""
import argparse
import os

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import cargo_toml
from .checker import Checker, feedback, serious
from .local import open_backend

INSTRUCTIONS = (
    "Use crateguard whenever you recommend, add or edit Rust dependencies (Cargo.toml). "
    "Call check_rust_dependencies with your proposed [dependencies] BEFORE showing them to the user. "
    "If anything is serious (HALLUCINATED, NO_SUCH_VERSION, VULNERABLE), use the suggested fix or "
    "fix_cargo_toml, and never recommend a crate that crateguard says does not exist."
)
mcp = FastMCP("crateguard", instructions=INSTRUCTIONS)
_checker = None
# The tools only read data (crates.io index and the advisory data); they never change anything.
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True)


def _ck():
    global _checker
    if _checker is None:
        _checker = Checker(open_backend())
    return _checker


def _summary(results):
    bad = serious(results)
    return {
        "safe": not bad,
        "serious_count": len(bad),
        "summary": (f"{len(bad)} serious problem(s) in {len(results)} dependencies." if bad
                    else f"All {len(results)} dependencies passed (no invented crates, missing versions or known vulnerabilities)."),
        "feedback": feedback(results) or "No changes needed.",
        "results": results,
    }


@mcp.tool(annotations=READ_ONLY)
def check_rust_dependencies(cargo_toml_text: str) -> dict:
    """Check Rust dependencies for invented crates, versions that do not exist, and known RustSec vulnerabilities.

    Accepts a whole Cargo.toml, just a [dependencies] section, or lines like `serde = "1"`.
    Returns a verdict per crate (HALLUCINATED, NO_SUCH_VERSION, VULNERABLE, OLD_FLOOR, UNMAINTAINED, OK),
    the advisory IDs, and the exact safe replacement to use.
    """
    deps = cargo_toml.dependencies(cargo_toml.extract(cargo_toml_text))
    return _summary(_ck().check_all(deps))


@mcp.tool(annotations=READ_ONLY)
def check_crate(name: str, version: str = "*") -> dict:
    """Check a single crate and version requirement, e.g. name="time", version="0.1"."""
    return _summary([_ck().check(name, version)])


@mcp.tool(annotations=READ_ONLY)
def fix_cargo_toml(cargo_toml_text: str) -> dict:
    """Return a repaired Cargo.toml: unsafe versions raised to the newest safe release, invented names corrected
    where the real crate is known, other invented crates commented out. Comments and features are kept."""
    text = cargo_toml.extract(cargo_toml_text)
    results = _ck().check_all(cargo_toml.dependencies(text))
    fixes, needs_human = {}, []
    for r in results:
        if r["verdict"] not in ("HALLUCINATED", "NO_SUCH_VERSION", "VULNERABLE", "OLD_FLOOR"):
            continue
        if r["fix"] and r["fix"]["req"]:
            fixes[r["crate"]] = r["fix"]
        elif r["verdict"] == "HALLUCINATED":
            fixes[r["crate"]] = {"crate": None, "req": None}
            needs_human.append(f"{r['crate']}: does not exist and no real replacement is known; choose a crate yourself")
        else:
            needs_human.append(f"{r['crate']}: every release has a known vulnerability; choose another crate")
    out = _summary(results)
    out["fixed_cargo_toml"] = cargo_toml.rewrite(text, fixes)
    out["needs_human_decision"] = needs_human
    return out


@mcp.custom_route("/.well-known/openai-apps-challenge", methods=["GET"])
async def _openai_challenge(request):
    """Domain check for the ChatGPT app directory: set CRATEGUARD_OPENAI_CHALLENGE to the token OpenAI shows."""
    from starlette.responses import PlainTextResponse
    return PlainTextResponse(os.environ.get("CRATEGUARD_OPENAI_CHALLENGE", ""))


@mcp.custom_route("/", methods=["GET"])
async def _home(request):
    from starlette.responses import PlainTextResponse
    return PlainTextResponse("crateguard plugin is running. Connect your AI app to /mcp")


def main():
    ap = argparse.ArgumentParser(prog="crateguard-mcp", description="crateguard plugin (MCP server) for AI assistants")
    ap.add_argument("--http", action="store_true", help="run as a web service (Streamable HTTP at /mcp) instead of stdio")
    ap.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    a = ap.parse_args()
    if a.http:
        mcp.settings.host = a.host
        mcp.settings.port = a.port
        mcp.settings.stateless_http = True  # each request stands alone, so restarts on free hosting don't break chats
        mcp.run(transport="streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
