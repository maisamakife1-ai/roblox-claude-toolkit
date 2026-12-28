# Roblox change review

Use this as a starting point. Preserve project-specific instructions.

## Before editing

- Read the relevant project JSON. Map each changed source path to its Studio service. Identify what runs on the server, on each client and in shared modules.
- Run `python check_rojo.py default.project.json` if the checker is installed at the root. Compare findings before and after. Investigate shared paths with the maintainer before moving anything.
- Agree on one observable behavior and identify which files own it. Keep place-only assets outside the patch unless explicitly requested.

## During implementation

- Keep reward, inventory and progression changes on the server. Validate player state, values, ownership and cooldowns before applying changes.
- Identify the cleanup path for connections, delayed callbacks and instances on despawn, repeated activation and player departure.
- Keep work out of per-frame callbacks unless it depends on that frame. Record what would be measured before claiming performance gains.
- Keep credentials and private asset files out of commits. Ask before publishing, installing plugins or changing a live place.

## Verification handoff

Report changed files, expected behavior, tests actually run, remaining Studio checks and how to revert. For multiplayer changes include a two-client test with separate expected outcomes for the actor and observer.
