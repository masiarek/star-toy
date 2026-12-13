"""The lesson trace: one list of events, rendered as lesson text and as private JSONL.

Every event says who acted (device, box, server, trustees, counter, lesson), whether its
values are PUBLIC or SECRET, and at which detail level it appears:
summary (1) < steps (2) < full (3).
"""
import json

from .shortcuts import SHORTCUTS

LEVELS = {"summary": 1, "steps": 2, "full": 3}
EVENT_FIELDS = ("step", "phase", "actor", "visibility", "subject", "operation", "inputs", "formula",
                "substitution", "output", "reason", "shortcut", "check", "verdict")


class Trace:
    def __init__(self):
        self.events = []
        self.phase = None
        self.shortcuts_used = []

    def _add(self, **fields):
        ev = {k: None for k in EVENT_FIELDS}
        ev.update(fields)
        ev["step"] = len(self.events) + 1
        if ev["phase"] is None:
            ev["phase"] = self.phase
        self.events.append(ev)
        return ev

    def stage(self, title: str):
        """Start one of the ten lesson stages, e.g. "05 Lock"."""
        self.phase = title
        self._add(actor="lesson", visibility="PUBLIC", operation="stage", level=1, text=f"== {title} ==")

    def say(self, actor: str, text: str, *, level: int = 2, secret: bool = False, **fields):
        self._add(actor=actor, visibility="SECRET" if secret else "PUBLIC", text=text, level=level, **fields)

    def secret(self, actor: str, text: str, *, level: int = 2, **fields):
        self.say(actor, text, level=level, secret=True, **fields)

    def shortcut(self, sid: str, subject: str, *, actual_value=None, source=None, level: int = 2):
        """Show a shortcut where it takes effect. The full explanation appears the first time."""
        s = SHORTCUTS[sid]
        first = sid not in self.shortcuts_used
        if first:
            self.shortcuts_used.append(sid)
        self._add(actor="lesson", visibility="PUBLIC", subject=subject, operation="shortcut", shortcut=sid,
                  check=s["check"], level=level if first else max(level, 3),
                  text=f"{sid} • {self.phase} • {subject} • " + (s["told"] if first else "(see above)"),
                  normal_practice=s["normal"], toy_choice=s["toy"], reason=s["reason"],
                  consequence=s["consequence"], affected_check=s["check"],
                  actual_value=actual_value, source=source)

    def render(self, level: str, show_secrets: bool) -> str:
        limit = LEVELS[level]
        lines, hidden = [], 0

        def flush():
            nonlocal hidden
            if hidden:
                lines.append(f"    ‹{hidden} secret line{'s' if hidden > 1 else ''} hidden: rerun with --show-secrets›")
                hidden = 0

        for ev in self.events:
            if ev["level"] > limit:
                continue
            if ev["visibility"] == "SECRET" and not show_secrets:
                hidden += 1
                continue
            flush()
            if ev["operation"] == "stage":
                lines.append("")
                lines.append(ev["text"])
            elif ev["operation"] == "shortcut":
                text = ev["text"]
                if show_secrets and ev.get("actual_value") is not None:
                    text += f" Here: {ev['actual_value']} (from {ev['source']})."
                lines.append(text)
            else:
                lines.append(f"[{ev['actor']}][{ev['visibility']}] {ev['text']}")
        flush()
        return "\n".join(lines).lstrip("\n") + "\n"

    def jsonl(self) -> str:
        return "".join(json.dumps(ev, sort_keys=True, ensure_ascii=False) + "\n" for ev in self.events)
