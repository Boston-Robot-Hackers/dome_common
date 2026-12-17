# dome_common

Plain Python that two or more DOME packages need.

- **No ROS, and no import of another DOME package.** Everything may depend on this, so it depends on nothing.
- **Code comes here only when two packages already use it.** Not because they might.
- **Message types don't belong here.** They live in the `*_msgs` packages.

## What is in it

`dome_common.files`:

- **`dome_home()`** is the folder DOME keeps its data in: `$DOME_HOME`, or `~/.dome` if that is not set. Every path under it starts here.
- **`write_text_safely(path, text)`** replaces a file in one step, so a reader sees the old text or the new, never an empty or half-written file.

Build it before the packages that use it (`colcon build` does so by itself when it builds them all). Its work is tracked in dome2, the lead repo.

```bash
/usr/bin/python3 -m pytest test    # from this folder
```
