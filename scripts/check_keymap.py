#!/usr/bin/env python3
"""Replay macboard's key rules and compare every result with tests/keymap.golden.tsv.

Each golden row is one keyboard (QWERTY or built-in), one app or VS Code surface, and
one chord, with what Karabiner sends and, in VS Code, the keybindings.json command that
then runs. The check also fails on a rule an earlier rule shadows with a different
result, and on a rule that can never fire. Karabiner has no offline replay of its own:
karabiner_cli only lints, so the first-match logic here mirrors Karabiner's.

Usage:
    check_keymap.py [RENDERED_JSON]   check, and lint RENDERED_JSON too when given
    check_keymap.py --update          rewrite the golden file from the current rules
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GOLDEN = REPO / "tests" / "keymap.golden.tsv"
sys.path.insert(0, str(REPO / "scripts"))
import vscode_keybindings

# A fixed render, so the golden file does not depend on what this Mac has installed.
SHOTTR = {
    "area": {
        "key_code": "2",
        "modifiers": ["shift", "command"],
        "label": "Cmd+Shift+2",
    },
    "fullscreen": {
        "key_code": "1",
        "modifiers": ["shift", "command"],
        "label": "Cmd+Shift+1",
    },
}
GROUP = {
    "control": {"left_control", "right_control"},
    "shift": {"left_shift", "right_shift"},
    "option": {"left_option", "right_option"},
    "command": {"left_command", "right_command"},
}
VSCODE = "com.microsoft.VSCode"
# Context keys VS Code sets on each surface, for the when-clauses in keybindings.json.
SURFACES = {
    "editor": {
        "editorTextFocus": True,
        "editorFocus": True,
        "textInputFocus": True,
        "editorLangId": "python",
    },
    "markdown": {
        "editorTextFocus": True,
        "editorFocus": True,
        "textInputFocus": True,
        "editorLangId": "markdown",
    },
    "terminal": {"terminalFocus": True},
    # The Claude Code panel is a webview: no editor or terminal focus keys.
    "panel": {},
}
APPS = [
    ("VSCode-editor", VSCODE, "editor"),
    ("VSCode-markdown", VSCODE, "markdown"),
    ("VSCode-terminal", VSCODE, "terminal"),
    ("VSCode-panel", VSCODE, "panel"),
    ("Ghostty", "com.mitchellh.ghostty", None),
    ("Brave", "com.brave.Browser", None),
    ("Slack", "com.tinyspeck.slackmacgap", None),
    ("Finder", "com.apple.finder", None),
    ("Thincast", "com.thincast.rdc.app", None),
]
C, S, A, W, RA = (
    "left_control",
    "left_shift",
    "left_option",
    "left_command",
    "right_option",
)
LABELS = {C: "Ctrl", S: "Shift", A: "Alt", W: "Win", RA: "RightAlt"}
CHORDS = [
    *[(x, {C}) for x in "cvxzyasfwtnrlp"],
    *[(x, {C, S}) for x in "cvztpf"],
    ("insert", {C}),
    ("insert", {S}),
    ("delete_forward", set()),
    ("delete_forward", {S}),
    ("delete_forward", {C}),
    ("home", set()),
    ("home", {S}),
    ("home", {C}),
    ("end", {C, S}),
    ("left_arrow", {C}),
    ("left_arrow", {C, S}),
    ("up_arrow", {C}),
    ("delete_or_backspace", {C}),
    ("return_or_enter", {C}),
    ("slash", {C}),
    ("spacebar", {C}),
    ("tab", {A}),
    ("tab", {W}),
    ("f4", {A}),
    ("f4", {W}),
    ("left_arrow", {W}),
    ("l", {A}),
    ("left_option", set()),
    ("f1", set()),
    ("f5", set()),
    ("f11", set()),
    ("print_screen", set()),
    *[(d, {W, S}) for d in "345"],
    ("left_command", set()),
    ("l", {W}),
    ("l", {C, A}),
    ("q", {W}),
    ("spacebar", {W}),
    ("c", {W}),
    ("v", {W}),
    ("left_arrow", {A}),
    ("left_arrow", {RA}),
    ("left_arrow", {RA, S}),
    ("left_arrow", {RA, C}),
    ("down_arrow", {RA}),
    ("delete_or_backspace", {RA}),
    ("f8", {RA}),
]
NOT_ON_BUILT_IN = {"insert", "delete_forward", "home", "end", "print_screen"}
VSCODE_KEYS = {
    "left_arrow": "left",
    "right_arrow": "right",
    "up_arrow": "up",
    "down_arrow": "down",
    "delete_or_backspace": "backspace",
    "delete_forward": "delete",
    "return_or_enter": "enter",
    "slash": "/",
    "spacebar": "space",
    "page_up": "pageup",
    "page_down": "pagedown",
}
VSCODE_MODS = {"control": "ctrl", "shift": "shift", "option": "alt", "command": "cmd"}


def render() -> list:
    """Render macboard.jsonnet with AltTab and Shottr present."""
    out = subprocess.run(
        [
            "jsonnet",
            "--tla-code",
            "has_alttab=true",
            "--tla-code",
            "shottr_capture=" + json.dumps(SHOTTR),
            str(REPO / "jsonnet" / "macboard.jsonnet"),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return json.loads(out.stdout)["rules"]


def side_free(mod: str) -> str:
    return re.sub(r"^(left|right)_", "", mod)


def scope(m: dict) -> tuple:
    """Return (kind, bundles, built_in) for a manipulator's conditions."""
    kind, bundles, built_in = "all", frozenset(), None
    for c in m.get("conditions", []):
        if c["type"].startswith("frontmost_application"):
            kind = "if" if c["type"].endswith("_if") else "unless"
            bundles = frozenset(c["bundle_identifiers"])
        elif c["type"].startswith("device"):
            built_in = c["type"] == "device_if"
    return kind, bundles, built_in


def applies(m: dict, bundle: str, built_in: bool) -> bool:
    kind, bundles, dev = scope(m)
    hit = any(re.search(b, bundle) for b in bundles)
    if (kind == "if" and not hit) or (kind == "unless" and hit):
        return False
    return dev is None or dev == built_in


def output(m: dict, extra: set) -> str:
    """Describe what a manipulator sends, with passed-through modifiers added."""
    parts = []
    for field, label in (("to", ""), ("to_if_alone", "alone=")):
        for t in m.get(field, []):
            if "shell_command" in t:
                parts.append(label + "shell")
                continue
            key_fields = (
                "key_code",
                "apple_vendor_keyboard_key_code",
                "consumer_key_code",
            )
            key = next(t[f] for f in key_fields if f in t)
            mods = {side_free(x) for x in t.get("modifiers", [])} | {
                side_free(x) for x in extra
            }
            parts.append(label + "+".join([*sorted(mods), key]))
    return " ".join(parts)


def match(rules: list, key: str, held: set, bundle: str, built_in: bool) -> tuple:
    """Return (manipulator, unconsumed modifiers) for the first match, else (None, held)."""
    for r in rules:
        for m in r["manipulators"]:
            f = m["from"]
            if f.get("key_code") != key:
                continue
            mods = f.get("modifiers", {})
            used = set()
            for x in mods.get("mandatory", []):
                hit = held & GROUP.get(x, {x})
                if not hit:
                    break
                used |= hit
            else:
                extra = held - used
                optional = mods.get("optional", [])
                if extra and "any" not in optional and not extra <= set(optional):
                    continue
                if applies(m, bundle, built_in):
                    return m, extra
    return None, held


def fire(rules: list, key: str, held: set, bundle: str, built_in: bool) -> str:
    """Return what Karabiner sends for the chord.

    Rules match the physical keys. A held modifier that a rule remaps (the built-in Cmd/Option
    swap in remote desktops) goes out as its remapped key.
    """

    def sent_as(mod: str) -> str:
        m, _ = match(rules, mod, set(), bundle, built_in)
        to = (m or {}).get("to", [{}])[0].get("key_code", mod)
        return to if to in set().union(*GROUP.values()) else mod

    m, extra = match(rules, key, held, bundle, built_in)
    extra = {sent_as(x) for x in extra}
    if m:
        return output(m, extra)
    return "raw " + "+".join([*sorted(side_free(h) for h in extra), key])


def when_holds(clause: str, ctx: dict) -> bool:
    """Evaluate a keybindings.json when-clause made of && terms."""
    for term in (t.strip() for t in clause.split("&&") if t.strip()):
        if "!=" in term:
            name, value = (s.strip() for s in term.split("!="))
            ok = ctx.get(name) != value
        elif "==" in term:
            name, value = (s.strip() for s in term.split("=="))
            ok = ctx.get(name) == value
        elif term.startswith("!"):
            ok = not ctx.get(term[1:])
        else:
            ok = bool(ctx.get(term))
        if not ok:
            return False
    return True


def vscode_command(sent: str, surface: str) -> str:
    """Return the keybindings.json command VS Code runs for what Karabiner sent."""
    chord = sent.removeprefix("raw ").split("+")
    mods = {VSCODE_MODS.get(x, x) for x in chord[:-1]}
    want = mods | {VSCODE_KEYS.get(chord[-1], chord[-1])}
    found = "app default"
    for b in vscode_keybindings.BINDINGS:
        if " " in b["key"] or set(b["key"].split("+")) != want:
            continue
        if when_holds(b.get("when", ""), SURFACES[surface]):
            found = b["command"]
    return found


def replay(rules: list) -> list:
    rows = []
    for keyboard, built_in in (("qwerty", False), ("builtin", True)):
        for app, bundle, surface in APPS:
            for key, held in CHORDS:
                if built_in and key in NOT_ON_BUILT_IN:
                    continue
                sent = fire(rules, key, held, bundle, built_in)
                then = vscode_command(sent, surface) if surface else ""
                label = "+".join([*sorted(LABELS[h] for h in held), key])
                rows.append(f"{keyboard}\t{app}\t{label}\t{sent}\t{then}".rstrip("\t"))
    return rows


def implied(earlier: list, later: list) -> bool:
    """True when every chord holding `later`'s mandatory modifiers holds `earlier`'s."""
    return all(any(e == x or x in GROUP.get(e, ()) for x in later) for e in earlier)


def overlaps(a: tuple, b: tuple) -> bool:
    (ka, sa, da), (kb, sb, db) = a, b
    if da is not None and db is not None and da != db:
        return False
    if "all" in (ka, kb) or ka == kb == "unless":
        return True
    if ka == kb == "if":
        return bool(sa & sb)
    return bool((sa - sb) if ka == "if" else (sb - sa))


def lint(rules: list) -> list:
    """Return shadowed rules that lose their result, and rules that can never fire."""
    flat = [(r["description"], m) for r in rules for m in r["manipulators"]]
    problems = []
    for j, (late_desc, late) in enumerate(flat):
        lf = late["from"]
        for early_desc, early in flat[:j]:
            ef = early["from"]
            if "key_code" not in ef or ef["key_code"] != lf.get("key_code"):
                continue
            em, lm = ef.get("modifiers", {}), lf.get("modifiers", {})
            emand, lmand = em.get("mandatory", []), lm.get("mandatory", [])
            if not implied(emand, lmand) or not overlaps(scope(early), scope(late)):
                continue
            same = implied(lmand, emand)
            if not same and "any" not in em.get("optional", []):
                continue
            if same:
                # Same trigger: a narrower earlier rule is a deliberate per-app override.
                if scope(early)[0] == "all" or scope(early) == scope(late):
                    problems.append(
                        f"never fires: '{late_desc}' (caught by '{early_desc}')"
                    )
                continue
            extra = {
                x
                for x in lmand
                if not any(x == e or x in GROUP.get(e, ()) for e in emand)
            }
            got, want = output(early, extra), output(late, set())
            if got != want:
                problems.append(f"shadowed: '{late_desc}' sends {got}, wanted {want}")
    return problems


def diff(golden: list, rows: list) -> list:
    def by_chord(lines: list) -> dict:
        return {"\t".join(r.split("\t")[:3]): r for r in lines}

    want, got = by_chord(golden), by_chord(rows)
    return [
        f"changed: {want.get(k, k + ' (new)')}  ->  {got.get(k, '(gone)')}"
        for k in sorted(set(want) | set(got))
        if want.get(k) != got.get(k)
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "rendered", nargs="?", type=Path, help="installed render to lint too"
    )
    parser.add_argument("--update", action="store_true", help="rewrite the golden file")
    args = parser.parse_args()

    rules = render()
    problems = lint(rules)
    if args.rendered:
        problems += lint(json.loads(args.rendered.read_text(encoding="utf-8"))["rules"])
    rows = replay(rules)
    if args.update:
        GOLDEN.parent.mkdir(exist_ok=True)
        GOLDEN.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {len(rows)} rows to {GOLDEN.relative_to(REPO)}.")
    elif GOLDEN.exists():
        problems += diff(GOLDEN.read_text(encoding="utf-8").splitlines(), rows)
    else:
        problems.append(f"{GOLDEN.relative_to(REPO)} is missing: run with --update")
    for p in problems:
        print(p, file=sys.stderr)
    if problems:
        print(
            f"{len(problems)} keymap problem(s). For an intended change, run "
            "check_keymap.py --update and review the golden diff.",
            file=sys.stderr,
        )
        return 1
    print(f"Keymap OK: {len(rows)} chords match the golden table.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
