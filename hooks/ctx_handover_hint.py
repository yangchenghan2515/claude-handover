#!/usr/bin/env python3
# Copyright 2026 yangchenghan2515
# SPDX-License-Identifier: Apache-2.0
"""UserPromptSubmit hook of the handover plugin.

When this session's context passes 40 % / 60 %, it adds one line for Claude
(not for the user) that points to the handover skill's "When to hand over" rule.

Context = input + cache_read + cache_creation tokens of the last main-thread
assistant message in the transcript. Window: CTX_WINDOW env var if set;
otherwise 200_000, raised to 1_000_000 once the context is already larger
than 200_000. A window guessed too small gives early reminders (visible);
too large would give none (silent), so the guess errs small. Prints nothing
below 40 %, and nothing on any error: a prompt is never blocked.

Self-check: python3 ctx_handover_hint.py --test <transcript.jsonl> <expected_pct>
            (set CTX_WINDOW for the transcript's window if it is not 200k)
"""
import json, os, sys


def window(tok):
    """Return (window, guessed)."""
    env = os.environ.get("CTX_WINDOW", "")
    if env.isascii() and env.isdigit() and len(env) <= 12 and int(env) > 0:  # calibration knob: plain digits only
        return int(env), False
    return (1_000_000 if tok > 200_000 else 200_000), True


def last_context_tokens(path):
    with open(path, "rb") as f:
        lines = f.read().splitlines()
    for raw in reversed(lines):
        try:
            r = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(r, dict) or r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        m = r.get("message")
        u = m.get("usage") if isinstance(m, dict) else None
        if not isinstance(u, dict):
            continue
        parts = [u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")]
        if not all(type(v) is int and 0 <= v < 10**8 for v in parts):
            continue  # malformed line: keep looking further back
        tok = sum(parts)
        if tok > 0:  # API-error lines carry an all-zero usage; skip them
            return tok
    return None


def hint(pct, guessed=False):
    if pct < 40:
        return ""
    head = f"[context {pct}%" + (", window guessed; get_usage wins if present" if guessed else "") + "] "
    head += ("Past 60%: offer a handover at the start of your reply. " if pct >= 60
             else "Past 40%: offer a handover at the next seam. ")
    return head + ("See the handover skill, 'When to hand over'. Offer = a non-blocking 'Hand over' button in "
                   "wrap_up, or one line at the end of the reply where there is no wrap_up (also in an autonomous "
                   "mode). Invoke the skill only on a turn the user's own message started (a button click counts); "
                   "on other turns show the offer, note it in the recap and keep working. Side-question forks "
                   "(/btw) and side sessions that report to a parent ignore this; a relay session started by a "
                   "handover applies it. Reply to the user in their language.")


def percent(tok):
    w, guessed = window(tok)
    return 100 * tok // w, guessed  # floor: 39.9% must not read as 40%


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--test":
        tok = last_context_tokens(sys.argv[2])
        pct, _ = percent(tok)
        assert pct == int(sys.argv[3]), (pct, sys.argv[3])
        assert hint(39) == "" and "40%" in hint(40) and "60%" in hint(61) and "guessed" in hint(50, True)
        saved = os.environ.pop("CTX_WINDOW", None)  # the guess, and bad values that fall back to it
        for bad in (None, "0", "1M", "-5", "\u00b2", "9" * 5000):
            if bad is not None:
                os.environ["CTX_WINDOW"] = bad
            assert window(200_000) == (200_000, True) and window(200_001) == (1_000_000, True), bad
        assert percent(79_999)[0] == 39 and percent(80_000)[0] == 40 and percent(119_999)[0] == 59  # floor, not round
        os.environ["CTX_WINDOW"] = "1000000"
        assert window(50_000) == (1_000_000, False)
        os.environ.pop("CTX_WINDOW")
        if saved is not None:
            os.environ["CTX_WINDOW"] = saved
        import tempfile  # an API-error line at the end must not hide the real usage
        err = {"type": "assistant", "message": {"model": "<synthetic>", "usage": {"input_tokens": 0}}}
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as t:
            t.write(open(sys.argv[2]).read().rstrip("\n") + "\n" + json.dumps(err) + "\n")
        assert last_context_tokens(t.name) == tok
        os.unlink(t.name)
        print("ok", pct)
        return
    try:
        data = json.load(sys.stdin)
        tok = last_context_tokens(data["transcript_path"])
        msg = hint(*percent(tok)) if tok else ""
    except Exception:
        return  # never block a prompt because of this hint
    if msg:
        print(msg)


if __name__ == "__main__":
    main()
