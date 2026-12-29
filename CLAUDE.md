# CLAUDE.md

acheron is a Wayland compositor on wlroots 0.20, written in Blood 0.0.25. `README.md` covers
features, keys and gaps.

## Commands

`blood check`, `blood test`, `blood lint`, `blood build acheron.main -o acheron`, and
`gen/run.sh` after changing `gen/offsets.c` or upgrading wlroots. The scripts in `test/` run
the built binary on a hidden display. Never run it on the session's own display from a test.

## Design

- **C calls Blood through one function**, `on_signal` in `core/callbacks.blood`. State that
  callbacks need is in C memory: a server block and a record per object (`core/server.blood`).
- **What cannot wait is done in the callback**: input, frames, and replies the protocols require
  at once. Everything else is queued and handled by `core/compositor.blood` in ordinary Blood.
- **A record outlives its object.** `retire` removes listeners (wlroots asserts they are gone)
  and marks it dead; the main loop frees it. Check `R_ALIVE` before touching `R_PTR`.
- **X11 windows are views** with `R_X11` set; `core/views.blood` is where they differ.
- **`policy/` is pure**: no wlroots, no I/O. This is what a window manager replaces.
- **Two renderers draw the scene.** `core/frame.blood` and `core/render.blood` are ours (Vulkan);
  wlroots' is the fallback, chosen frame by frame in `commit_output`. Vulkan struct layouts and
  the shaders in `shaders/` are generated into `sys/vk_offsets.blood` by `gen/run.sh`.
- **Struct layouts are generated** into `sys/offsets.blood`; never write an offset by hand.
- Every C pointer is a `u64`. New C symbols must be admitted by `ffi` in `package.blood`.
- `std.os.args()` does not include the program name.
