# macboard

> **macboard is a muscle-memory tool, first and foremost.**

It makes a **Mac keyboard behave like a Windows/Linux (QWERTY) keyboard** so the keymap
your hands have already burned in over years keeps working on macOS. This isn't about a
"better" layout — it's about **zero relearning**. The reflexes you use on Linux and Windows
should fire correctly on the Mac too, so you never have to retrain your fingers (or fight
them) just because you switched machines. Everything below exists to protect that muscle
memory; every other feature is in service of it.

## Who this is for

Developers and infra people who **routinely swap between macOS, Linux, and Windows** and are sick of the
mental context-shift *every single time* — the one forced purely by the junk difference in
modifier conventions. Windows and Linux put **Ctrl** in the bottom-left corner and use it
for copy / paste / save / select-all / interrupt; macOS uses **Command** for all of those
and parks Control somewhere your fingers never expect. So every keyboard switch costs you a
tax: "wait, is this the Mac one?" macboard deletes that tax. The Mac's bottom-left (world) key
becomes your Ctrl and the Windows-style shortcuts just work, so you stop thinking about the
keyboard and get back to work.

**Especially when docked.** The scenario: a MacBook on a docking station driving
an external monitor with a full-size **Windows/PC keyboard** plugged in. That external
keyboard sends a *real* Ctrl — which macOS normally ignores for copy/paste — so macboard's
`Ctrl→Cmd` translation is exactly what makes `Ctrl+C` actually copy on it. The `Ctrl→Cmd`
matrix applies to **both** the external PC keyboard and the MacBook's built-in keyboard
identically, and follows you across undock / redock and hot-plugging. Swap your hands
between the two keyboards mid-task and nothing changes under your fingers. The
keyboard-specific tweaks fill gaps on the built-in board: its spacebar-adjacent key is
Command where a PC has Alt, and it has no PrtSc, Home, End, PgUp or PgDn.

Built on [Karabiner-Elements](https://karabiner-elements.pqrs.org/) and a fork of
[rux616/karabiner-windows-mode](https://github.com/rux616/karabiner-windows-mode).
Apple Silicon MacBook (tested on an M-series Air), recent macOS. **macOS only.**

## What it does

| Area | Behavior |
|------|----------|
| **Globe key (bottom-left)** | Acts as **Control**. One-way `fn → left_control` simple modification — your real Control key is untouched, you just gain a Control in the Windows position. |
| **Ctrl shortcuts** | `Ctrl+C/V/X/Z/A/S/F/W/T/N/…` are translated to their `Cmd` equivalents (copy/paste/cut/undo/select-all/save/find/close/new-tab/new) — Windows-style — **everywhere except terminals and IDEs**. |
| **System terminals (Terminal.app, Ghostty, iTerm2, …)** | Exempted from the translation, so **`Ctrl+C` = interrupt (SIGINT)** like on Linux. `Ctrl+Shift+C/V` = copy/paste; `Ctrl+←/→` and `Home`/`End` word/line motion come from the shell bindings ([`shell/macboard.zsh`](shell/macboard.zsh)). |
| **Command keys** | Unchanged and additive: `Cmd+C` still copies, so copy works from *both* the Globe/Control key and Command. |
| **Top function row** | Real **F1–F12** by default (on both keyboards). The rare Mac system ops move to a **Right-Option layer**. |
| **Right-Option + F1…F12** | Brightness ↓↑, Mission Control, Spotlight, keyboard backlight ↓↑, ⏮ ⏯ ⏭, mute, volume ↓↑. |
| **Screenshots** | "PrintScreen" means **every** way of asking: the external QWERTY's `PrintScreen` key **and** the Mac's `Cmd+Shift+3/4/5`. If [Shottr](https://shottr.cc/) is installed it serves all of them — `Cmd+Shift+3` grabs the screen, `PrintScreen`/`Cmd+Shift+4`/`Cmd+Shift+5` grab an area — and it's launched if it was quit. The installer reads Shottr's *own* hotkeys (defaults `Cmd+Shift+2` area, `Cmd+Shift+1` full screen), so a custom binding is honoured. No Shottr, and `PrintScreen` opens the macOS screenshot toolbar while `Cmd+Shift+3/4/5` stay native. macboard never installs Shottr: install or remove it yourself, then re-run `./install.sh`. |
| **Windows Delete key** | Forward-deletes in text (native); in **Finder**, `Delete` = move to Trash, `Shift+Delete` = delete immediately. On the built-in keyboard, `Right-Option+Backspace` = forward delete. |
| **Windows nav keys** | `Home`/`End`, `Ctrl+Left/Right` (word jump), `Ctrl+Backspace/Delete` (word delete), `Alt+F4` (quit), etc. -- from windows-mode. On the built-in keyboard, `Right-Option+Left/Right/Up/Down` = `Home`/`End`/`PgUp`/`PgDn`, with `Shift` and `Ctrl` working as on the real keys. |
| **VS Code / Cursor** | Editor gets Windows-style **Ctrl shortcuts via `keybindings.json`** (additive; Cmd still works; your bindings win). The **Claude Code panel** additionally gets `Ctrl+C/X/Z/A` (copy/cut/undo/select-all) and `Home`/`End` at the Karabiner level, because its webview input can't be reached by `keybindings.json`. The **integrated terminal** is best-effort (selection-aware `Ctrl+C` copy, else SIGINT). |
| **Alt+Tab** | Per-**window** switching via the [AltTab](https://alt-tab-macos.netlify.app/) app (installed by the installer). When AltTab is installed and running, `Alt+Tab` (`Option+Tab`) is left **raw** for it; otherwise the config falls back to `Option+Tab → Cmd+Tab` (the macOS per-app switcher). On the **built-in keyboard** (whose spacebar-adjacent key is Command, not Option) `Cmd+Tab` is redirected to `Option+Tab` so it reaches AltTab too — scoped to the built-in keyboard, so the external QWERTY is untouched. |
| **Remote desktop and VMs (Thincast, Citrix, Windows App, Horizon, Parallels, Fusion, UTM)** | Exempt from the matrix -- keys pass through **raw** so the remote Linux/Windows session handles them natively. Tapping Win opens the remote's launcher, not Spotlight. `PrintScreen` arrives as F13, because macOS has no PrtSc key code, so the remote end has to map it. `Globe->Control` still applies, so Globe stays your Ctrl *into* the session. On the built-in keyboard the left Cmd and Option swap, so the key beside the spacebar is Alt and Option is Win, as on a PC. `Option+L` locks the Mac, and `Cmd+Shift+3/4/5` send F13 for a remote screenshot. |

### Why a "matrix" and not just a key swap?

On Linux the *same* Ctrl key means "copy" to apps and "interrupt" to the terminal.
On macOS that split lives across **two** keys — GUI copy is `Cmd+C`, terminal interrupt
is `Ctrl+C`. To put both back on one corner key, the software has to translate
`Ctrl→Cmd` **only in GUI apps** and leave terminals raw. That conditional translation
is the rule "matrix." A plain key swap can't be context-aware, and your external PC
keyboard (which sends a real Ctrl) needs the translation to copy at all — so the matrix
is unavoidable, not incidental.

## Install

```bash
./install.sh           # merge macboard into your existing profile
./install.sh --clean    # wipe existing keymap config, install macboard-only
```

The installer is idempotent and:
1. Ensures Karabiner-Elements, `jsonnet`, and **AltTab** are installed (via Homebrew), and
   launches AltTab so it can claim `Alt+Tab`.
2. Renders `jsonnet/macboard.jsonnet` → `json/macboard.json` and lints it. **If AltTab is
   installed and running**, `Alt+Tab` (`Option+Tab`) is left raw so AltTab's per-window
   switcher gets it; otherwise the `Option+Tab → Cmd+Tab` (macOS app-switcher) fallback is
   compiled in (`--tla-code has_alttab=…`).
3. **Backs up** `~/.config/karabiner/karabiner.json` (timestamped).
4. Applies the `fn→left_control` simple-mod and the full ruleset. By default it
   **merges** into your active profile; `--clean` instead replaces your whole config
   with a single pristine macboard profile (other profiles / per-device settings dropped;
   Karabiner re-detects devices automatically).
5. Sets the top row to standard F1–F12 (`fnState`).
6. Disables the macOS **"Move left/right a space"**, **Mission Control** (`Ctrl+Up`),
   **Application windows** (`Ctrl+Down`) and **Show Desktop** (`F11`) shortcuts, so those keys
   reach the app or remote session. Mission Control stays on `Right-Option+F3`.
7. Adds Windows-style **Ctrl keybindings to VS Code / Cursor** (`keybindings.json`) —
   additive: your Cmd shortcuts and your own bindings are kept, and the integrated terminal
   keeps the shell's `Ctrl` keys. Skipped if neither is installed.
8. Copies [`shell/macboard.zsh`](shell/macboard.zsh) to `~/.config/macboard/` and sources
   that copy from your **`~/.zshrc`**, so terminal word/line motion (`Ctrl+Left/Right`,
   `Home`/`End`) loads in every new shell and survives the clone being moved or deleted.
   An older line that sourced the clone directly is replaced.

It's **idempotent**: every step changes only what's actually out of date, and a file is
backed up only when it's modified — so repeat runs are no-ops, not a pile of backups.

Grant Karabiner **Input Monitoring** / **Accessibility** permission if prompted.

> ⚠️ **Log out and back in (or restart) after installing.** macOS only applies the
> F-key (`fnState`) and system-shortcut changes at login -- until you do, the top row,
> `F11` and `Ctrl+arrows` won't behave yet.

The installer adds the shell-bindings `source` line to your `~/.zshrc` automatically (step 8
above). To wire it up by hand — or in a different shell rc — add:

```sh
[ -f "$HOME/.config/macboard/macboard.zsh" ] && source "$HOME/.config/macboard/macboard.zsh"
```

After editing `shell/macboard.zsh` in the repo, refresh the copy with
`python3 scripts/zshrc.py install .` (no Karabiner re-merge or logout needed).

## Uninstall

```bash
./uninstall.sh
```

Restores the most recent pre-install backup, reverts the F-key (`fnState`), Spaces,
Mission Control and Show Desktop shortcuts, removes the `macboard.zsh` source line from your
`~/.zshrc` and deletes `~/.config/macboard/macboard.zsh`. (Karabiner-Elements and AltTab
themselves are left installed.)

## Customize

Rules live in [`jsonnet/macboard.jsonnet`](jsonnet/macboard.jsonnet) (our amendments —
media layer, screenshot keys, Finder delete, the AltTab fallback) layered on the vendored
[`jsonnet/windows_shortcuts.jsonnet`](jsonnet/windows_shortcuts.jsonnet) (the matrix). It
takes two top-level args, both set by the installer from what it detects: `has_alttab`
(default `false`) and `shottr_capture` (default `null`, else the hotkey object that
[`scripts/shottr_hotkey.py`](scripts/shottr_hotkey.py) reads out of Shottr's prefs).
Edit, then re-run `./install.sh`. It first runs
[`scripts/check_keymap.py`](scripts/check_keymap.py), which replays every combo in
[`tests/keymap.golden.tsv`](tests/keymap.golden.tsv) (both keyboards, Mac apps, VS Code
surfaces, a remote desktop) and stops on a changed row, a shadowed rule or one that can
never fire. For an intended change run `python3 scripts/check_keymap.py --update` and
review the golden diff.

## Caveats

- It's **SIGINT** (interrupt), which is the correct Linux `Ctrl+C` behavior — not
  literally SIGTERM.
- The full matrix overrides some macOS Control defaults in GUI apps (e.g. `Ctrl+A` =
  Select All instead of start-of-line). `Ctrl+click` and lock (`Ctrl+Cmd+Q`) still work.
- macboard **disables the macOS Spaces, Mission Control, Application windows and Show
  Desktop shortcuts** so `Ctrl+arrows` and `F11` reach apps and remote sessions. Use a
  swipe or `Right-Option+F3` for Mission Control. **Requires a logout/restart** to take
  effect.
- **Terminal** word/line motion (`Ctrl+←/→`, `Ctrl+Backspace/Delete`, `Home`/`End`) comes
  from the shell bindings in [`shell/macboard.zsh`](shell/macboard.zsh), which the installer
  copies to `~/.config/macboard/` and sources from `~/.zshrc`. New shells pick it up automatically; `source ~/.zshrc` in any
  already-open ones.
- **VS Code / Cursor need a restart** after install: macboard sets
  `keyboard.dispatch: keyCode` so the editor honors the Globe→Control remap (without it,
  *none* of the editor Ctrl bindings fire), and that setting only applies on restart.
- **AltTab grabs `Option+Tab` globally**, so inside a remote-desktop client (Thincast/RDP)
  it fires the *Mac's* window switcher rather than sending `Alt+Tab` to the remote. Add the
  client under AltTab → **Exceptions** if you want `Alt+Tab` to reach the session.
- On the **built-in keyboard** Globe is Control, so there is no `fn` layer. Forward delete
  is `Right-Option+Backspace` and `Home`/`End`/`PgUp`/`PgDn` are `Right-Option+arrows`.
  (An external PC keyboard has those keys.)

## License

[Apache-2.0](LICENSE) © HyperI (see [NOTICE](NOTICE)). The vendored files under `jsonnet/` (from
[rux616/karabiner-windows-mode](https://github.com/rux616/karabiner-windows-mode)) are
public-domain (Unlicense) and retain that dedication.

## Credits

- [rux616/karabiner-windows-mode](https://github.com/rux616/karabiner-windows-mode) — the core ruleset (Unlicense).
- [Karabiner-Elements](https://github.com/pqrs-org/Karabiner-Elements) by pqrs.org.
