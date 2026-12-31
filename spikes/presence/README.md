# Presence (spike)

Not product code. A Claude Code hook that records what each session in this project is doing right now, so that the animation preview can show friends' agents live, also when nobody commits.

- `python3 spikes/presence/join.py` adds the hook to `.claude/settings.local.json`, which is personal and ignored by git. `--leave` removes it. Sessions started afterwards pick it up; an open session asks for a review in its `/hooks` menu.
- `hook.py` writes one small file per session to `~/.puppet-master/presence/`: the state (working, waiting, idle, ended), the current activity in a few words, and the last 30 activities. It keeps tool names, file paths inside the project and, for shell commands, only a known program and action such as "git push". It never keeps prompts, replies, file contents, command text or output, makes no network call, and always exits 0.
- `spikes/animation-preview/serve.py` reads those files and, with the room key, publishes states and activities to the talk branch, sealed so that only friends with the key can read them.

The room key is a passphrase in `~/.puppet-master/room-key` or in `PM_ROOM_KEY`. Friends share it privately, never through the repository.
