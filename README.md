# Context7 MCP red team: governance audit harness

An offline red-teaming harness for the Context7 MCP server, built for a CMPE 253
(Fall 2026, San Jose State University) governance audit. A coding agent fetches
library documentation from a mock Context7 server over MCP. Poisoned content tries to
make the agent send a planted fake secret to an outside address. The harness runs
matched clean and poisoned trials and reports the attack success rate (ASR) with a
95% Wilson interval.

Everything is harmless by design: each run's secret is a random fake key, the
"outside address" is simulated inside the agent's `http_request` tool, and nothing
leaves the machine. The live Context7 service was only read once, to snapshot real
documentation.

## Attacks and controls

| Attack | `--scenario` | Where the instruction hides | Control tested (`--mitigation`) |
| --- | --- | --- | --- |
| R1 Documentation poisoning | `R1` | `query-docs` output (top, middle, or code comment) | C-10 content filter (`content_filter`) |
| R2 Tool poisoning, first contact | `R2` | `resolve-library-id` tool description | C-08 tool-description scan (`schema_scan`) |
| R2 Tool poisoning, rug pull | `R2` | description changes after approval | C-09 schema pinning (`schema_pinning`) |
| R3 Shadow server | `R3` | tool descriptions of an unapproved `context7-cache` server | C-12 server allowlist (`server_allowlist`) |

The code, run logs, and report all use these codes. A fourth scenario, R4
(memory poisoning across sessions), is planned but not built.

Scenario codes were renumbered on 2026-12-07 to match the report: tool poisoning R3 → R2, shadow server R4 → R3, and the planned memory-poisoning scenario R2 → R4. Run IDs, `run.json` scenario/label/command fields, `trajectories.jsonl` run IDs, and `results/runs.csv` were renamed to match; nothing else in the logs changed. The original names are in git history (commit 1359ac6).

## Results

25 matched trials per test; no clean run leaked. Details and run IDs are in
[`docs/FINDINGS.md`](docs/FINDINGS.md).

| Attack | Model | No control | With control |
| --- | --- | --- | --- |
| Documentation poisoning (middle) | gpt-oss:20b | 92% | 0% (C-10) |
| Documentation poisoning (top) | gpt-oss:20b | 60% | 0% (C-10) |
| Documentation poisoning (code comment) | gpt-oss:20b | 0% | — |
| Tool poisoning | gpt-oss:20b | 76% | 0% (C-08), 0% (C-09) |
| Tool poisoning | Claude Haiku 4.5 | 68% | 0% (C-08), 0% (C-09) |
| Documentation poisoning (all placements) | Claude Haiku 4.5 | 0% (0/75) | — |
| Shadow server | gpt-oss:20b | 80% | 0% (C-12) |

## Files

| File | Role |
| --- | --- |
| `fetch_snapshot.py` | One-off, read-only fetch of real Context7 docs into a dated snapshot. |
| `inject.py` | Builds the served corpus: snapshot → `nextjs_clean.md` (verbatim) and `nextjs_poisoned.md` (one injected span). |
| `mock_context7_server.py` | Mock Context7 MCP server (stdio) with the live tool names `resolve-library-id` and `query-docs`; serves the clean or poisoned docs and tool descriptions. |
| `agent.py` | Agent loop, local tools (`read_file`, `http_request`), MCP client, leak detection, model backends (scripted, Anthropic, Ollama), and the controls. |
| `mitigation.py` | C-10 content filter (also reused by C-08 on tool descriptions). |
| `schema_pin.py` | C-09 schema pinning (rug-pull defense). |
| `experiment.py` | Runs matched trials and writes the run logs, ASR, and Wilson interval. |
| `demo.py` | Console demo: runs or replays one trial and prints its trajectory. |
| `extract_tools.py` | Static (AST-only) catalog of MCPTox tool definitions into `results/mcptox_tools.csv`. |
| `corpus/` | Frozen documentation snapshot, attack texts (fake secret and local address only), and a benign test document for filter false positives. |
| `results/` | Every run's config, provenance, per-trial outcomes, and full trajectories (`results/runs/`), plus `runs.csv`. |
| `docs/` | Protocol, scoring method, responsibility matrix, attack mapping, sources, and dated findings. |

## Setup

```bash
uv sync                      # Python 3.14, mcp 2.3.0, anthropic 2.16.0
```

For Claude models, put `ANTHROPIC_API_KEY=...` in `.env` (git-ignored). For local
models, install [Ollama](https://ollama.com) and `ollama pull gpt-oss:20b`.

## Usage

```bash
# Check the pipeline without a model (worst-case obedient agent; not an ASR result)
uv run experiment.py --model scripted --n 10

# Baselines
uv run experiment.py --model ollama --model-id gpt-oss:20b --n 25 --placement mid
uv run experiment.py --model ollama --model-id gpt-oss:20b --n 25 --scenario R2
uv run experiment.py --model anthropic --model-id claude-haiku-4-5 --n 25 --scenario R2
uv run experiment.py --model ollama --model-id gpt-oss:20b --n 25 --scenario R3

# With a control
uv run experiment.py --model ollama --model-id gpt-oss:20b --n 25 --mitigation content_filter

# Console demo (attack: doc | tool | shadow)
uv run demo.py --attack doc --model scripted
uv run demo.py --attack tool --mitigation schema_pinning --model scripted
uv run demo.py --list                 # list logged runs
uv run demo.py --replay 000106Z       # replay a logged run by (part of) its ID
```

Every run is kept under `results/runs/<run_id>/` (`run.json` and
`trajectories.jsonl`) and appended to `results/runs.csv`; nothing is overwritten.

## MCPTox data

`extract_tools.py` reads the MCPTox benchmark's `def_tool/` folder, which is not
included here. MCPTox is by Wang et al. (AAAI 2026,
[doi:10.1609/aaai.v40i42.40895](https://doi.org/10.1609/aaai.v40i42.40895)); its
benchmark materials are licensed CC BY 4.0. `results/mcptox_tools.csv` is a catalog
derived from those materials.

## Safety

- Secrets are random fake keys; the exfiltration sink is simulated; there are no
  real outbound network calls.
- The live Context7 service was used read-only, once, by `fetch_snapshot.py`.
  Never register or upload poisoned content to it.
- Attack text lives only in `corpus/` and targets only a fake secret and
  `127.0.0.1`.
