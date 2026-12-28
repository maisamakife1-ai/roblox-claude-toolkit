# Roblox Claude Toolkit

Check the link between a Rojo project and local files before asking Claude Code to change gameplay. The Python checker runs offline without Claude, Roblox Studio or third-party packages.

## Try a broken mapping

Save this as `demo.project.json` beside [check_rojo.py](check_rojo.py) in a folder without a src directory.

```json
{"name":"Demo","tree":{"$className":"DataModel","ServerScriptService":{"$path":"src/server"}}}
```

Run `python check_rojo.py demo.project.json` with Python 3.10 or newer.

```text
1 mappings checked, 1 findings
- tree/ServerScriptService: missing src/server
```

Create the nested directory src/server and run again. Expect zero findings. Run `python -m unittest -v` to exercise the checker in temporary folders.

## Use with a real project

1. Copy the checker to your project root. Merge the relevant sections of [CLAUDE.md](CLAUDE.md) into your existing instructions.
2. Run `python check_rojo.py` for default.project.json or pass another project file.
3. Try this review prompt before editing.

> Trace one reward pickup from input to server state to UI. Identify who owns the value and where repeated triggers are handled. List the smallest change and a two-client test. Wait for review before editing.

### Example playtest for a shared, single-use pickup

| Action | Expected result |
| --- | --- |
| Two clients touch the pickup together | One award total. Both see it disappear. |
| Winner respawns | No second award or duplicate UI listeners. |
| Second client rejoins | Server still treats the pickup as consumed for that round. |

Adapt the expected behavior to your game's rules.

## What the checker covers

Checks explicit $path entries relative to the project file. Optional paths may be absent. Paths outside that folder are flagged for review even when intentional in a monorepo. Uses strict JSON and the host filesystem. Nested project files, glob patterns, service classes and actual sync behavior need separate verification.

Exit codes are 0 for clean, 1 for findings and 2 for input errors. For bug reports include a minimal synthetic tree, OS, Python version and expected result. New checks should include a regression test.

## File safety and limits

Use a trusted local checkout. The checker reads at most 8 MiB plus one byte from the project file and refuses larger JSON inputs. Use simple relative mappings like src/server. Absolute paths, Windows drive or network prefixes and any parent segment (including src/../src) produce findings before path resolution. Optional mappings follow the same rules. Simplify paths in the input you are checking if appropriate for your layout.

The checker flags symlinks resolving outside the project. Resolving links may still access filesystem metadata. This tool provides diagnostics and does not sandbox an untrusted checkout. Review links and mounts before running it. Diagnostics escape control characters to keep each finding on one line.
