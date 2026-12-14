# Standards Registry

This folder holds the **living engineering and artistic standards** for `dinidu-scenery-srilanka`.

## How It Works

1. `registry.json` tracks every feature category (`airports`, `roads-and-rail`, `landmarks-and-pois`, `aerial-imagery`, `terrain-and-dem`, `vegetation-and-water`, plus any new regional/cultural categories added over time such as `chaityas`, `kovils`, `tanks-wewas`, `tea-estates`, `bridges`, or `harbors`).
2. Only `msfs-compatibility` starts as `"approved"` because it captures baseline MSFS 2020 + 2024 engine safety rules.
3. All domain standards start as `"draft"`. When a request needs a `"draft"` or missing standard, the agent MUST ask the maintainer to confirm/define the rules before generating scenery files, then update the `.md` file and mark it `"approved"` in `registry.json`.
