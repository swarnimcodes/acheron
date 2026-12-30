# CLAUDE.md

acheron is a Wayland compositor on wlroots 0.20, written in Blood 0.0.25. `README.md` covers
features, keys and gaps.

## Commands

`blood check`, `blood test`, `blood lint`, `blood build acheron.main -o acheron`, and
`gen/run.sh` after changing `gen/offsets.c` or upgrading wlroots. The scripts in `test/` run
the built binary on a hidden display. Never run it on the session's own display from a test.

## Layout

All files are in the one `acheron` namespace; folders only group them, so moving a file needs
no code change.

| Folder | Holds |
| --- | --- |
| `main.blood` | arguments and start-up order |
| `server/` | the shared C state, the callback wlroots calls, creating everything |
| `compositor/` | the main loop, and arranging screens |
| `input/` | keyboard, pointer, devices |
| `windows/` | xdg windows and popups, layer surfaces, X11 |
| `protocols/` | screens arriving and being configured, locking, activation and idle |
| `render/` | our renderers, their shaders, the performance overlay |
| `bench/` | the benchmark; `server/bench.blood` records the frames for it |
| `config/` | loading the config and putting it into effect |
| `policy/` | pure: the window model and config parsing |
| `ipc/` | the command socket: its protocol (pure), the server and `acheron msg` |
| `sys/`, `gen/` | C declarations and generated layouts, and what generates them |

## Design

- **C calls Blood through one function**, `on_signal` in `server/dispatch.blood`. State that
  callbacks need is in C memory: a server block and a record per object (`server/state.blood`).
- **What cannot wait is done in the callback**: input, frames, and replies the protocols require
  at once. Everything else is queued and handled by `compositor/loop.blood` in ordinary Blood.
- **A record outlives its object.** `retire` removes listeners (wlroots asserts they are gone)
  and marks it dead; the main loop frees it. Check `R_ALIVE` before touching `R_PTR`.
- **X11 windows are views** with `R_X11` set; `windows/views.blood` is where they differ.
- **`policy/` is pure**: no wlroots, no I/O. It is the window manager; `ipc/protocol.blood`, the
  command socket's words, is pure too.
- **We draw the scene ourselves.** `render/frame.blood` turns it into shapes and damage,
  `render/visible.blood` into the pieces that can be seen, and `render/gl.blood` (default) or
  `render/paint.blood` (Vulkan) draws them. wlroots' renderer is the fallback, frame by frame.
  `gen/run.sh` generates the shaders into `sys/gl_shaders.blood` and `sys/vk_offsets.blood`.
- **Frames are put off** until just before the refresh (`render/pace.blood`), only on screens
  that report refresh times. The hidden display does not, so test with `ACHERON_LATE=force`.
- **Damage is tracked by the scene, except for rounded borders** (`render/rings.blood`). Check
  any change to drawing with `test/damage.sh DIR`, with and without `WLR_RENDERER=vulkan`.
- **`S_SCRATCH` is 64 bytes.** Writing past it lands in the table of keys taken by bindings.
- **Speed claims come from `bench/run.py`**, against river and wlroots' renderers.
- **Struct layouts are generated** into `sys/offsets.blood`; never write an offset by hand.
- Every C pointer is a `u64`. New C symbols must be admitted by `ffi` in `package.blood`.
- `std.os.args()` does not include the program name.
