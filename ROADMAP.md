# Roadmap

## Now: everything phlegethon does, on acheron

acheron is the compositor and window manager. phlegethon becomes the shell on top of it: bar,
launcher, notifications, tray and dropdowns, each its own process. Nothing is kept for
compatibility with river or with earlier configs.

### 1. Window management
- [x] Layouts `bsp`, `tall`, `monocle`, `scrolling`, chosen per workspace
- [x] Focus and move by direction; previous workspace; split and gap keys
- [x] Focus follows the pointer
- [x] Float rules; password prompts float
- [x] Workspaces assigned to monitors; monitor mode, position and scale in the config
- [x] Keys without a modifier (volume, brightness, Print); phlegethon's default keys
- [x] Separate touchpad and mouse settings

### 2. For the shell
- [x] A command socket: state, events, commands, live settings
- [x] Window titles and application ids
- [x] A session's own defaults beneath the user's config (`ACHERON_DEFAULTS`)

### 3. The shell (in phlegethon)
- [x] Bar as its own layer-shell process, fed by the socket
- [x] Volume and brightness popup
- [x] Launcher, dropdowns, notifications and click-to-focus on acheron
- [ ] Tray on acheron: built and shown by the bar, not yet tried with an application
- [x] One theme for shell and borders

### 4. A session
- [x] Session entry and `phlegethon --session`; the display handed to system services
- [x] Screen off when idle (`wlr-output-power-management`)
- [x] Night light: gamma ramps applied to the screen under our renderer

### 5. To check on the real screen
- [ ] A whole session from a TTY and from the login screen
- [ ] Night light (`wlsunset`): a hidden display has no gamma table to test against
- [ ] Screen off and on (`swayidle` with `wlopm`)
- [ ] Two real monitors, and unplugging one

# Later: faster, smoother and lighter than the others

- Standard workspace and window-list protocols (`ext-workspace`, foreign toplevel), for other
  bars and docks

The bar: on every `bench/run.py` scene, no more CPU, GPU time, memory or power than the best of
river (with phlegethon), wlroots' GLES2 renderer and wlroots' Vulkan renderer, with no more
late frames and no more delay. Figures that count come from a real screen.

## Done so far

The default renderer is OpenGL ES. On the AMD chip measured, Vulkan took about twice the GPU
time for the same frames, in ours and in wlroots' renderer alike; it stays available with
`WLR_RENDERER=vulkan`, uses less memory, and there the CPU still waits for the GPU and YUV
video is left to wlroots.

On the hidden display, against river with phlegethon (2026-12-30, on a quiet machine): less
memory in every scene; less CPU for video, fullscreen video and busy windows, and no more
anywhere beyond noise; no GPU work at all for fullscreen video, otherwise level, except that
dragging among busy windows may cost slightly more. Delay is level or slightly better. Power,
missed frames and late drawing need a real screen, so nothing is proven about smoothness there.

## Performance

- [x] Repaint only what changed (buffer age, from the scene's damage ring)
- [x] Do not draw what is hidden under opaque windows
- [x] Hand a fullscreen client's buffer straight to the screen
- [x] Skip the cursor pass when the hardware draws the cursor
- [x] Do not wait for the GPU on the CPU (give the display a fence)
- [x] Skip the upload pass when nothing was uploaded
- [ ] Keep image views and descriptor sets between frames
- [x] Tell the display which part changed (lets a panel refresh itself)
- [ ] No memory allocation in the frame path
- [x] Bring CPU per frame level with wlroots' GLES2 renderer, rounded corners included
- [ ] Sample shared-memory windows without copying them (`VK_EXT_external_memory_host`)
- [x] Upload only the damaged part of shared-memory windows, with the least copying
- [ ] Put video and the cursor on hardware planes
- [x] Draw YUV video ourselves instead of falling back
- [ ] Draw on a rotated screen ourselves

## Smoothness

- [x] Start drawing as late before the refresh as is safe (less delay). First full real-screen
      run (2026-12-30): a window drawing every frame is shown in 15.9 ms, against 32.4 without
      it and 32.2 under river. That run also showed two faults, both since fixed and tested only
      on the hidden display: windows were told to draw twice for each refresh (half their frames
      thrown away), and a refresh stamped just ahead of the clock left about half the frames
      drawn at once (beside video, shown in 32.5 ms).
- [x] Checked on a real screen (2026-12-30, five runs, plugged in). Drawn to shown: 16.7 ms
      against 32.4 under river, 16.9 against 32.8 beside video and busy terminals, with no frame
      thrown away. Key to screen is level (11.6 and 12.1; the same share of presses, 17%, waits
      over a refresh). CPU: 6.5% against 6.7% animating, 4.3% against 6.2% video, 8.6% against
      11.2% loaded.
- [ ] Animating one window, the GPU does about a quarter more work than under river (51 against
      41 Mcycles/s); without late drawing it is level
- [ ] Measure power on battery, with long runs
- [ ] Give the render thread and the GPU queue high priority
- [ ] Explicit sync with clients (`linux-drm-syncobj-v1`), without blocking on a slow client
- [ ] Tearing for fullscreen games that ask (`tearing-control-v1`)
- [ ] Variable refresh rate
- [ ] Animations for opening, closing, moving and switching workspaces, paced by presentation
- [ ] `fifo-v1` and `commit-timing-v1`

## Features

- [ ] Shadows, blur, per-window opacity
- [ ] `fractional-scale-v1` sharpness, per-screen scale
- [ ] Gamma control (night light)
- [ ] Screen capture (`ext-image-copy-capture-v1`)
- [ ] Touchpad gestures and pointer constraints
- [ ] Input methods (`text-input-v3`, `input-method-v2`)
- [ ] Bar, launcher and notifications from phlegethon

## Known gaps

- [ ] A change behind a rounded corner can leave the corner stale (the scene treats windows
      as square)
- [ ] A GTK window with its own decorations shows a black strip on its left edge
- [ ] "Failed to disable CRTC" in the DRM log

## Measuring

- [x] Memory in the report
- [x] river with phlegethon as a baseline
- [ ] Power and delay on a real screen (needs a run from a text console; river has only been
      run by the benchmark on the hidden display)
