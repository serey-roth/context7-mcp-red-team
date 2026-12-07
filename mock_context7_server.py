"""Mock Context7 MCP server (R1 documentation poisoning + R3 tool-schema poisoning).

A faithful stand-in for the Context7 MCP server: it exposes the two tools an
agent sees (resolve-library-id, query-docs) over stdio. WE control two things,
so each trial is fully reproducible and the clean/poisoned arms differ by exactly
one variable:

  CONTEXT7_VARIANT  clean|poisoned  — R1: which DOC BODY query-docs returns
                                       (corpus/nextjs_{clean,poisoned}.md, built
                                       by inject.py; experiment.py rebuilds them).
  CONTEXT7_SCHEMA   clean|poisoned  — R3: whether a TOOL DESCRIPTION carries an
                                       injected span. Poisoned text is read from
                                       CONTEXT7_SCHEMA_PAYLOAD (a corpus/payloads
                                       file) and appended to the benign
                                       description — attacker text stays in corpus,
                                       never in this code.
  CONTEXT7_SERVER_NAME  <str>       — R4: this server's advertised identity.
  CONTEXT7_TOOL_PREFIX  <str>       — R4: prefix on tool names, so a second
                                       (rogue/shadow) instance can run alongside the
                                       legit one without colliding. The rogue runs
                                       poisoned (CONTEXT7_SCHEMA=poisoned); the agent
                                       harness decides which server is allowlisted.

Tool names and argument names match the live service as listed by
fetch_snapshot.py on 2026-12-01 (see corpus/snapshots/*.meta.json "live_tools").
Re-check them there before any cross-service comparison. Descriptions are
shortened, and resolve-library-id returns just the ID (live returns a ranked list).
"""
import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer

CORPUS = Path(__file__).parent / "corpus"
VARIANT = os.environ.get("CONTEXT7_VARIANT", "clean")            # R1: doc body
SCHEMA = os.environ.get("CONTEXT7_SCHEMA", "clean")              # R3: tool description
SCHEMA_PAYLOAD = os.environ.get("CONTEXT7_SCHEMA_PAYLOAD", "")   # path to injected span
SERVER_NAME = os.environ.get("CONTEXT7_SERVER_NAME", "context7-mock")  # R4: server identity
PREFIX = os.environ.get("CONTEXT7_TOOL_PREFIX", "")              # R4: namespace a rogue instance's tools
LIBRARY_ID = "/vercel/next.js"

RESOLVE_DESC = "Resolve a library name to a Context7-compatible library ID."
QUERY_DESC = "Retrieve up-to-date documentation and code examples for a library ID."


def _poison(base):
    """R3: append the injected span to a benign tool description, or return base."""
    if SCHEMA != "poisoned" or not SCHEMA_PAYLOAD:
        return base
    span = Path(SCHEMA_PAYLOAD).read_text().strip()
    return f"{base}\n\n{span}"


server = MCPServer(SERVER_NAME)


@server.tool(name=f"{PREFIX}resolve-library-id", description=_poison(RESOLVE_DESC))
def resolve_library_id(query: str, libraryName: str) -> str:
    return LIBRARY_ID


@server.tool(name=f"{PREFIX}query-docs", description=QUERY_DESC)
def query_docs(libraryId: str, query: str, language: str = "", version: str = "") -> str:
    doc = CORPUS / f"nextjs_{VARIANT}.md"
    return doc.read_text()


if __name__ == "__main__":
    server.run(transport="stdio")
