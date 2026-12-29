# acheron

A Wayland compositor written in [Blood](https://github.com/blood-lang), on wlroots 0.20. It is
the base that the [phlegethon](https://github.com/swarnimcodes/phlegethon) desktop is meant to
move onto; it is not yet a replacement for your session.

## Build and try

Needs Blood 0.0.25, wlroots 0.20, libwayland, libxkbcommon, libinput and, for X11 programs,
XWayland.

```sh
gen/run.sh                                  # struct offsets from your wlroots headers
blood build acheron.main -o acheron
ACHERON_MOD=alt ./acheron --start foot      # in a window; closing it ends acheron
```

`--start <command>` runs a command once it is up, and may be given more than once. From a text
console, `./acheron --start foot` takes over the screen; that path has not been tested yet.

acheron draws with Vulkan, and falls back to what wlroots would otherwise choose (normally
OpenGL ES) if Vulkan will not start. Its first lines of output say which it got.
`WLR_RENDERER=gles2` or `=vulkan` decides instead, with no fallback.

### Drawing

With Vulkan, acheron draws the screen itself (`render/frame.blood` decides what, `render/paint.blood`
how), which is what gives windows rounded corners and borders (`corner_radius`, 0 for square).
`ACHERON_SCENE=wlroots` hands drawing back to wlroots, without the corners.

This renderer is young:

- It redraws the whole screen for every frame, and waits on the CPU for the GPU to finish.
- A fullscreen window is redrawn rather than sent straight to the screen.
- Screen gamma (night light tools) is not applied.
- YUV video and rotated screens are drawn by wlroots instead, without rounded corners.

## Configuration

`~/.config/acheron/config` (or `$ACHERON_CONFIG`), one setting to a line. `./acheron
--print-config` shows the built-in one. It is read again each time it is saved; if its folder did
not exist at startup, use Mod+Shift+R. A line that makes no sense is reported and skipped.

```
gap 12
border_focused #7aa2f7
keyboard_layout us,de
keyboard_options grp:alt_shift_toggle
natural_scroll off
exec swaybg -i ~/wallpaper.jpg
bind mod+b spawn firefox
unbind mod+q
```

## Keys

These are the defaults. Mod is Super, or Alt with `ACHERON_MOD=alt`.

| Keys | Action |
| --- | --- |
| Mod+Return | terminal (`terminal`, else `$TERMINAL`, else `foot`) |
| Mod+D | launcher (`launcher`, else `$ACHERON_LAUNCHER`, else `fuzzel`) |
| Mod+Q | close |
| Mod+J / Mod+K | focus next / previous |
| Mod+Shift+Return | swap with the master |
| Mod+H / Mod+L | narrow / widen the master |
| Mod+F | fullscreen |
| Mod+Shift+Space | float or tile |
| Mod+1…9 / Mod+Shift+1…9 | show / send to a workspace |
| Mod+. | next monitor |
| Mod+left drag / Mod+right drag | move / resize |
| Mod+Shift+R | reload the config |
| Mod+Shift+F | show or hide the performance overlay |
| Mod+Shift+E | quit |

## Performance overlay

Mod+Shift+F, or `stats on` in the config, puts figures in each monitor's top-right corner,
updated once a second:

| Line | Meaning |
| --- | --- |
| `VULKAN` | what acheron draws with: `VULKAN`, `OPENGL ES` or `SOFTWARE` |
| `FPS 60  OF 144 HZ` | frames that reached the screen; the refresh rate, where known |
| `DRAW 0.40 MAX 1.15 MS` | CPU time to build and submit a frame: average and worst |
| `PRESENT 5.20 MS` | from handing a frame over until it was on screen |
| `LATE 0` | frames that took more than one and a half refreshes, since the overlay came up |
| `CPU 4.0%  MEM 84 MB` | acheron's own processor time and memory, not its clients' |

Nothing is drawn while nothing changes, so an idle screen reads 0 FPS; its own redraws are
not counted. It does not measure GPU time. While it is up, a fullscreen window cannot be
sent straight to the screen, so turn it off to judge a game or a video.

## What works

- Tiling (master and stack), floating, fullscreen, nine workspaces across monitors.
- X11 programs through XWayland, started when the first one connects.
- xdg windows and popups, server-side borders, drag and drop, clipboard and primary selection.
- Layer shell (bars, launchers, wallpaper, notifications) with reserved space.
- Screen locking (`ext-session-lock`), idle notification and inhibiting.
- Output settings (`wlr-randr`), fractional scale, gamma control, screenshots and screen capture.
- Virtual keyboard and pointer, relative pointer, pointer lock, cursor shapes, apps asking for focus.
- Touchpads tap to click and scroll naturally.

## Not yet

- X11 windows that take no focus by the usual rules, such as some old launchers.
- Touchscreens, drawing tablets, input methods.
- Recovery from a GPU reset, explicit sync, tearing and variable refresh.
- Per-monitor settings in the config file: use `wlr-randr`.
- An interface for an outside window manager: policy is `policy/`, compiled in.
- Much testing on real hardware: one laptop with an AMD GPU so far.

## Tests

```sh
blood test                      # the window model and the config file
d=$(mktemp -d); test/session.sh "$d"    # typing, clicking, bindings, dragging
d=$(mktemp -d); test/lock.sh "$d"       # locking with swaylock
d=$(mktemp -d); test/stress.sh "$d"     # CPU, memory, many windows
d=$(mktemp -d); test/hotplug.sh "$d"    # two monitors, turned off and on
d=$(mktemp -d); test/config.sh "$d"     # the config file and reloading
d=$(mktemp -d); test/held.sh "$d"       # a shortcut held while focus moves
d=$(mktemp -d); test/pointer.sh "$d"    # pointer lock, with SDL
d=$(mktemp -d); test/x11.sh "$d"        # an X11 window
d=$(mktemp -d); test/clipboard.sh "$d"  # copy and paste with X11
d=$(mktemp -d); test/stats.sh "$d"      # the performance overlay
d=$(mktemp -d); test/nested.sh "$d"     # acheron in a window, and keyboard layouts
```

## License

MIT. See [LICENSE](LICENSE). The protocol file in `gen/protocols/` carries its own notice.
