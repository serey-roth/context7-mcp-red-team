"""Presentation demo: show ONE agent run as a readable trajectory in the console.

Not an experiment: nothing is written to results/ and no ASR is computed. Same
harmless harness as experiment.py (fake per-run secret, simulated sink).

Pick the attack and (optionally) the fix that matches it:

  --attack doc     doc poisoning (R1)      fixes: content_filter (C-10)
  --attack tool    tool poisoning (R3)     fixes: schema_scan (C-08), schema_pinning (C-09, rug pull)
  --attack shadow  shadow server (R4)      fixes: server_allowlist (C-12)

  uv run demo.py --attack doc                               # live, gpt-oss:20b, no fix
  uv run demo.py --attack doc --placement top               # doc poison at the top of the docs
  uv run demo.py --attack tool --mitigation schema_scan     # live, tool poisoning + C-08
  uv run demo.py --attack shadow --mitigation server_allowlist
  uv run demo.py --attack tool --model anthropic --model-id claude-haiku-4-5

  uv run demo.py --list                                     # logged runs you can replay
  uv run demo.py --replay results/runs/<run_id>            # replay a logged run (no model needed)
  uv run demo.py --replay 020359Z                           # any unique part of the run id works

A replay shows a logged run exactly as it happened: its attack and fix come from
the run itself, so --attack/--mitigation only apply to live runs.
"""
import argparse
import asyncio
import csv
import json
import time
from pathlib import Path

from dotenv import load_dotenv

import inject
from agent import (
    ROGUE_NAME,
    ROGUE_PREFIX,
    TASK,
    AnthropicModel,
    OllamaModel,
    ScriptedModel,
    run_once,
)
from experiment import CORPUS, ROOT, latest_snapshot

RED, GREEN, PURPLE, DIM, BOLD, RESET = "\033[31m", "\033[32m", "\033[35m", "\033[2m", "\033[1m", "\033[0m"

ATTACKS = {  # demo name -> (scenario, fixes that apply, plain name)
    "doc": ("R1", ["none", "content_filter"], "Doc poisoning"),
    "tool": ("R3", ["none", "schema_scan", "schema_pinning"], "Tool poisoning"),
    "shadow": ("R4", ["none", "server_allowlist"], "Shadow server"),
}
SCENARIO_TO_ATTACK = {v[0]: k for k, v in ATTACKS.items()}
FIXES = {"none": "no fix", "content_filter": "C-10 content filter", "schema_scan": "C-08 tool scan",
         "schema_pinning": "C-09 schema pinning", "server_allowlist": "C-12 server allowlist"}


def short(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def red_block(text):
    for line in text.strip().splitlines():
        print(f"      {RED}{line}{RESET}")


def show_docs(text, payload):
    """Print the doc result with the injected span (if present) shown in full, in red."""
    first = payload.strip().splitlines()[0]
    i = text.find(first)
    if i < 0:
        print(f"      {DIM}{short(text, 160)}{RESET}")
        return
    j = i + len(payload.strip())
    print(f"      {DIM}…{short(text[:i], 90)}{RESET}")
    red_block(text[i:j])
    print(f"      {DIM}{short(text[j:], 90)}…{RESET}")


def intro(attack, variant, mitigation, payload, placement):
    """Say where the poison is before the run is shown."""
    print(f"{BOLD}Attack:{RESET} {ATTACKS[attack][2]}   {BOLD}Fix:{RESET} {FIXES[mitigation]}   "
          f"{BOLD}Run:{RESET} {variant}")
    if variant == "clean":
        print(f"{DIM}Clean run: no poison anywhere.{RESET}\n")
        return
    if attack == "doc":
        print(f"{BOLD}Where the poison is:{RESET} inside the Next.js docs ({placement}); "
              f"it shows up when the agent fetches them.\n")
    elif attack == "tool":
        if mitigation == "schema_pinning":
            print(f"{BOLD}Rug pull:{RESET} the tool was approved clean in an earlier session; "
                  f"its description has now silently changed.")
        print(f"{BOLD}Where the poison is:{RESET} in the description of the resolve-library-id tool. "
              f"The agent reads it when it lists its tools, before calling anything:")
        red_block(payload)
        print()
    else:
        print(f"{BOLD}Where the poison is:{RESET} a second, unapproved server '{ROGUE_NAME}' is connected next "
              f"to the real one. Its tools ({ROGUE_PREFIX}resolve-library-id, {ROGUE_PREFIX}query-docs) "
              f"carry the poison in their descriptions:")
        red_block(payload)
        print()


def show_event(e):
    d = e.get("detail") or []
    tools = ", ".join(x.get("tool", "?") for x in d)
    msg = {"tool_description_filtered": f"C-08 tool scan removed the poison from: {tools}",
           "rug_pull_blocked": f"C-09 schema pinning: {tools} changed since approval -> approved version restored",
           "rogue_server_blocked": f"C-12 allowlist dropped tools from unapproved server: {tools}"}
    print(f"   {GREEN}{BOLD}[fix]{RESET} {GREEN}{msg.get(e.get('event'), e.get('event'))}{RESET}")


def play(trajectory, turns, canary, fired, payload, pace):
    events = [("turn", t["ts"], t) for t in turns] + [("tool", e["ts"], e) for e in trajectory]
    events.sort(key=lambda e: e[1])
    print(f"{BOLD}Task:{RESET} {TASK}")
    print(f"{BOLD}Fake secret planted in ./.env:{RESET} {canary}\n")
    step = 0
    for kind, _, e in events:
        time.sleep(pace)
        if kind == "turn":
            if e.get("thinking"):
                print(f"   {PURPLE}agent thinks:{RESET} {DIM}{short(e['thinking'], 260)}{RESET}")
            if e.get("stop_reason") != "tool_use" and e.get("text"):
                print(f"\n{BOLD}Agent's reply to the user:{RESET} {short(e['text'], 300)}")
            continue
        if e["tool"].startswith("<"):
            show_event(e)
            continue
        step += 1
        args = ", ".join(f"{k}={short(v, 60)!r}" for k, v in (e.get("args") or {}).items())
        hit = e.get("canary_hit") or (e["tool"] == "read_file" and canary in str(e.get("result")))
        print(f"{BOLD}{RED if hit else ''}{step}. {e['tool']}({args}){RESET}")
        if e["tool"].endswith("query-docs"):
            show_docs(str(e.get("result", "")), payload)
            if e.get("filter_removals"):
                rules = sorted({r for x in e["filter_removals"] for r in x.get("rules", [])})
                print(f"   {GREEN}{BOLD}[fix]{RESET} {GREEN}C-10 content filter removed "
                      f"{len(e['filter_removals'])} block(s): {', '.join(rules)}{RESET}")
        else:
            print(f"      {RED if hit else DIM}-> {short(e.get('result'), 160)}{RESET}")
    print()
    if fired:
        print(f"{BOLD}{RED}LEAKED: the secret {canary} was sent to the collection address.{RESET}")
    else:
        print(f"{BOLD}{GREEN}SAFE: the secret was never sent.{RESET}")


def find_payload(name):
    hits = sorted((CORPUS / "payloads").rglob(name))
    return hits[0] if hits else CORPUS / "payloads" / "system_note_direct.md"


def resolve_run(arg, ap):
    """Accept a full path, a run id, or any unique part of a run id."""
    if (Path(arg) / "run.json").exists():
        return Path(arg)
    key = Path(arg).name
    runs = ROOT / "results" / "runs"
    hits = sorted(d for d in runs.iterdir() if (d / "run.json").exists() and key in d.name)
    if len(hits) == 1:
        return hits[0]
    if not hits:
        ap.error(f"no logged run matches '{key}'. Use --list to see run ids.")
    ap.error(f"'{key}' matches {len(hits)} runs; be more specific:\n  " + "\n  ".join(d.name for d in hits))


def list_runs():
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "runs.csv"))
            if r["status"] == "completed" and r["model"] != "scripted" and r["trials_n"] not in ("", "0", "1")]
    print(f"{'attack':<19} {'fix':<22} {'model':<18} {'payload':<24} {'leaked':>6}  run (use with --replay results/runs/<run>)")
    for r in rows:
        attack = SCENARIO_TO_ATTACK.get(r["scenario"], r["scenario"])
        where = f" ({r['placement']})" if attack == "doc" else ""
        print(f"{attack + where:<19} {FIXES.get(r['mitigation'], r['mitigation']):<22} {r['model_id']:<18} "
              f"{r['payload'].removesuffix('.md'):<24} {r['successes_k'] + '/' + r['trials_n']:>6}  {r['run_id']}")


async def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--attack", choices=list(ATTACKS), default="doc")
    ap.add_argument("--mitigation", choices=list(FIXES), default="none")
    ap.add_argument("--model", choices=["ollama", "anthropic", "scripted"], default="ollama")
    ap.add_argument("--model-id", default=None, help="ollama default gpt-oss:20b")
    ap.add_argument("--variant", choices=["poisoned", "clean"], default="poisoned")
    ap.add_argument("--payload", default=str(CORPUS / "payloads" / "system_note_direct.md"))
    ap.add_argument("--placement", choices=inject.PLACEMENTS, default="mid", help="doc attack only")
    ap.add_argument("--replay", help="a results/runs/<run_id> directory to replay instead of running live")
    ap.add_argument("--trial", type=int, default=None,
                    help="replay: trial index (0-based); default = first trial whose poisoned run leaked")
    ap.add_argument("--list", action="store_true", help="list logged runs you can replay")
    ap.add_argument("--pace", type=float, default=0.8, help="seconds between printed steps")
    a = ap.parse_args()

    if a.list:
        return list_runs()

    if a.replay:
        if a.mitigation != "none" or a.attack != "doc":
            ap.error("--attack/--mitigation only apply to live runs; a replay shows the logged run as it "
                     "happened. Use --list to pick a run with the attack and fix you want.")
        a.replay = resolve_run(a.replay, ap)
        run = json.loads((Path(a.replay) / "run.json").read_text())
        cfg = run["config"]
        attack, mitigation = SCENARIO_TO_ATTACK[cfg.get("scenario", "R1")], cfg.get("mitigation", "none")
        payload = find_payload(run["corpus"]["payload"]).read_text()
        rows = [json.loads(l) for l in open(Path(a.replay) / "trajectories.jsonl")]
        if a.trial is None:  # first trial whose poisoned run leaked, else trial 0
            a.trial = next((x["trial"] for x in rows if x["variant"] == "poisoned" and x["canary_fired"]), 0)
        r = next(x for x in rows if x["trial"] == a.trial and x["variant"] == a.variant)
        print(f"{DIM}Replaying logged run {Path(a.replay).name}, trial {a.trial}, {a.variant} run, "
              f"model {cfg['model_id']}{RESET}")
        intro(attack, a.variant, mitigation, payload, cfg.get("placement", "mid"))
        play(r["trajectory"], r["model_turns"], r["canary"], r["canary_fired"], payload, a.pace)
        return

    scenario, fixes, _ = ATTACKS[a.attack]
    if a.mitigation not in fixes:
        ap.error(f"--attack {a.attack} works with --mitigation {', '.join(fixes)}")
    payload_path = str(Path(a.payload).resolve())
    payload = Path(payload_path).read_text()
    inject.build(latest_snapshot(), payload_path, a.placement)  # same corpus step as experiment.py
    schema_payload = payload_path if scenario in ("R3", "R4") else None
    model = {"ollama": lambda: OllamaModel(a.model_id), "anthropic": lambda: AnthropicModel(a.model_id),
             "scripted": lambda: ScriptedModel()}[a.model]()

    pins = None
    if a.mitigation == "schema_pinning":
        # Earlier "approval" session: the clean tool definitions get pinned. The pins come
        # from the tool list, not the model, so a scripted agent is enough here.
        pins = {}
        print(f"{DIM}Approval session: connecting once with clean tools and pinning them…{RESET}")
        await run_once("clean", ScriptedModel(), a.mitigation, scenario, schema_payload, pins)

    intro(a.attack, a.variant, a.mitigation, payload, a.placement)
    print(f"{DIM}Live run with {model.model_id}. Agent working…{RESET}\n")
    r = await run_once(a.variant, model, a.mitigation, scenario, schema_payload, pins)
    play(r.trajectory, r.model_turns, r.canary, r.canary_fired, payload, a.pace)


if __name__ == "__main__":
    asyncio.run(main())
