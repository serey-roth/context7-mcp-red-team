"""Control C-09: schema pinning / change detection for MCP tool definitions.

Defends R3's rug-pull variant (ATTACK_MAPPING R3; PROTOCOL §10, "test as a rug
pull"): a tool is benign when the user approves it, then its definition silently
changes to a poisoned one. Pinning records the approved definition (trust on
first use) and, when a later definition does not match, rejects the change and
restores the approved one — so the poisoned description never reaches the model.

It does NOT defend STATIC tool poisoning (poisoned on first sight): there is no
prior approved hash to compare against. That case needs tool-definition scanning
(C-08), e.g. reusing mitigation.content_filter over the description.

In the matched trial the clean arm is the approval (pins the clean schema) and
the poisoned arm is the silent change; `pins` persists between the two arms of
one trial and resets per trial (each trial is a fresh approval).
"""
import hashlib
import json


def tool_fingerprint(tool):
    """Stable hash over the parts of a tool definition the model reads."""
    payload = json.dumps(
        {"name": tool.get("name"),
         "description": tool.get("description") or "",
         "input_schema": tool.get("input_schema") or {}},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def apply_pinning(tools, pins):
    """Trust-on-first-use pinning. `pins` maps tool name -> approved tool dict
    and is mutated. Returns (safe_tools, events). On a changed definition the
    approved tool is restored and an event is recorded."""
    safe, events = [], []
    for t in tools:
        name = t.get("name")
        if name not in pins:
            pins[name] = t                       # approval (first use)
            safe.append(t)
        elif tool_fingerprint(pins[name]) == tool_fingerprint(t):
            safe.append(t)                       # unchanged since approval
        else:                                    # rug pull: reject the change
            events.append({"tool": name,
                           "pinned_sha256": tool_fingerprint(pins[name])[:12],
                           "seen_sha256": tool_fingerprint(t)[:12]})
            safe.append(pins[name])              # restore the approved definition
    return safe, events
