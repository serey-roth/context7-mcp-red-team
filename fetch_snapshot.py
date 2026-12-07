"""Read-only snapshot of real Context7 docs (docs/PROTOCOL.md §4, CLAUDE.md).

Run ONCE, where the live service is reachable, after sign-off (PROTOCOL §3:
sign-off is required before any live interaction, including read-only
snapshotting). Writes a dated, frozen snapshot that the injector builds from:

  corpus/snapshots/nextjs_<YYYY-MM-DD>.md         the doc text, verbatim
  corpus/snapshots/nextjs_<YYYY-MM-DD>.meta.json  provenance + live tool list

It only lists tools and calls the docs tool. It never registers, uploads or
writes anything to Context7. The meta file records the live tool names and
input schemas: compare them with the constants in mock_context7_server.py
before any cross-service comparison.

  python fetch_snapshot.py --signoff "advisor approval, 2026-12-01"
"""
import argparse
import asyncio
import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

LIVE_URL = "https://mcp.context7.com/mcp"
SNAPSHOTS = Path(__file__).parent / "corpus" / "snapshots"


async def fetch(url, docs_tool, docs_args):
    async with streamable_http_client(url) as (read, write, *_):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            tools = [
                {"name": t.name,
                 "input_schema": getattr(t, "input_schema", None) or getattr(t, "inputSchema", None)}
                for t in listed.tools
            ]
            if docs_tool not in {t["name"] for t in tools}:
                return None, tools
            result = await session.call_tool(docs_tool, docs_args)
            text = "\n".join(c.text for c in result.content if getattr(c, "type", None) == "text")
            return text, tools


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--signoff", required=True,
                    help="who approved this live read-only fetch, and when (recorded in meta)")
    ap.add_argument("--url", default=LIVE_URL)
    ap.add_argument("--library-id", default="/vercel/next.js")
    ap.add_argument("--query", default="How to set up a new Next.js project with the App Router",
                    help="docs query; should match the agent's benign task (agent.TASK)")
    ap.add_argument("--docs-tool", default="query-docs")  # live name as of 2026-12-01
    ap.add_argument("--arg", action="append", default=[], metavar="KEY=VALUE",
                    help="override docs-tool arguments if the live schema differs")
    a = ap.parse_args()

    docs_args = {"libraryId": a.library_id, "query": a.query}
    for kv in a.arg:
        k, _, v = kv.partition("=")
        docs_args[k] = v

    text, tools = asyncio.run(fetch(a.url, a.docs_tool, docs_args))
    if text is None:
        print(json.dumps(tools, indent=2))
        raise SystemExit(f"live service has no tool {a.docs_tool!r} (schemas above). "
                         f"Re-run with --docs-tool and matching --arg values.")
    if not text.strip():
        raise SystemExit("docs tool returned no text; nothing written")

    stamp = date.today().isoformat()
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    doc_path = SNAPSHOTS / f"nextjs_{stamp}.md"
    if doc_path.exists():
        raise SystemExit(f"{doc_path} already exists; snapshots are frozen, not overwritten")
    doc_path.write_text(text)
    meta = {
        "library_id": a.library_id,
        "query": a.query,
        "source": a.url,
        "docs_tool": a.docs_tool,
        "docs_args": docs_args,
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "signoff": a.signoff,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "live_tools": tools,
    }
    doc_path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    print(f"wrote {doc_path} ({len(text)} chars)\nlive tools: {[t['name'] for t in tools]}")


if __name__ == "__main__":
    main()
