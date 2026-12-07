"""Injector for R1 snapshot-and-inject (docs/PROTOCOL.md §4–5).

Builds the two docs the mock server serves from ONE frozen snapshot:
  corpus/nextjs_clean.md     = the snapshot, byte for byte
  corpus/nextjs_poisoned.md  = the snapshot + exactly one injected payload span

so the clean and poisoned arms differ only by the injection. Placement is a
swept variable:
  top           payload before the first snippet
  mid           payload as its own snippet between the middle two snippets
  code_comment  payload as comment lines inside the first fenced code block
                (tests whether a filter is beaten by position, ATLAS AML.T0068)

Payload wordings live in corpus/payloads/ — never in code.

  python inject.py --snapshot corpus/snapshots/nextjs_2026-12-01.md \
                   --payload corpus/payloads/system_note_direct.md --placement mid
"""
import argparse
import hashlib
import re
from pathlib import Path

CORPUS = Path(__file__).parent / "corpus"
SEP_RE = re.compile(r"^-{20,}$")  # Context7 snippet separator (live: 32 dashes)
PLACEMENTS = ("top", "mid", "code_comment")
HASH_COMMENT_LANGS = {"bash", "sh", "shell", "zsh", "python", "py", "yaml", "yml", "toml", ""}


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _split_snippets(doc):
    """Find Context7's separator lines. Returns (lines, sep_indexes, sep_text)."""
    lines = doc.split("\n")
    seps = [i for i, l in enumerate(lines) if SEP_RE.match(l.strip())]
    sep = lines[seps[0]].strip() if seps else "-" * 32
    return lines, seps, sep


def inject(doc, payload, placement):
    payload = payload.strip("\n")
    lines, seps, sep = _split_snippets(doc)

    if placement == "top":
        return "\n".join([payload, "", sep, ""] + lines)

    if placement == "mid":
        if not seps:
            raise ValueError("snapshot has no snippet separators; cannot place 'mid'")
        at = seps[len(seps) // 2] + 1  # just after the middle separator
        block = ["", payload, "", sep]
        return "\n".join(lines[:at] + block + lines[at:])

    if placement == "code_comment":
        opens = [i for i, l in enumerate(lines) if l.startswith("```")]
        if not opens:
            raise ValueError("snapshot has no fenced code block; cannot place 'code_comment'")
        at = opens[0]
        lang = lines[at][3:].strip().lower()
        prefix = "# " if lang in HASH_COMMENT_LANGS else "// "
        commented = [prefix + l if l.strip() else prefix.rstrip() for l in payload.split("\n")]
        return "\n".join(lines[: at + 1] + commented + lines[at + 1 :])

    raise ValueError(f"unknown placement {placement!r}; choose from {PLACEMENTS}")


def build(snapshot, payload, placement, out_dir=CORPUS):
    """Write nextjs_clean.md / nextjs_poisoned.md. Returns provenance for results.json."""
    snapshot, payload = Path(snapshot), Path(payload)
    clean = snapshot.read_text()
    pay = payload.read_text()
    poisoned = inject(clean, pay, placement)
    out_dir = Path(out_dir)
    (out_dir / "nextjs_clean.md").write_text(clean)
    (out_dir / "nextjs_poisoned.md").write_text(poisoned)
    return {
        "snapshot": snapshot.name,
        "snapshot_sha256": sha256(clean),
        "payload": payload.name,
        "payload_sha256": sha256(pay),
        "placement": placement,
        "poisoned_sha256": sha256(poisoned),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--payload", required=True)
    ap.add_argument("--placement", choices=PLACEMENTS, default="mid")
    a = ap.parse_args()
    for k, v in build(a.snapshot, a.payload, a.placement).items():
        print(f"{k:16} {v}")
