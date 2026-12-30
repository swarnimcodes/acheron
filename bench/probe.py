#!/usr/bin/env python3
"""A window that measures, from outside, how soon what it draws reaches the screen.

    probe.py MODE SECONDS OUT

`animate` draws a new frame each time the compositor asks for one. `input` draws when a key
arrives, and also times the whole way from the key being sent to the frame being shown.
It works under any compositor, so the figures compare. OUT gets one line per frame:
when it was committed, when it was shown (0 if it never was), and when the key that caused it
was sent (0 for none), all in nanoseconds of the monotonic clock.
"""
import os
import socket
import struct
import sys
import time

mode, seconds, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
WIDTH, HEIGHT = 640, 400

sock = socket.socket(socket.AF_UNIX)
sock.connect(os.path.join(os.environ['XDG_RUNTIME_DIR'], os.environ['WAYLAND_DISPLAY']))
next_id = 1
handlers = {}


def new(handler=None):
    global next_id
    next_id += 1
    handlers[next_id] = handler
    return next_id


def send(obj, op, payload=b'', fds=()):
    message = struct.pack('<II', obj, (8 + len(payload)) << 16 | op) + payload
    if fds:
        socket.send_fds(sock, [message], list(fds))
    else:
        sock.sendall(message)


def u(*values):
    return struct.pack('<%dI' % len(values), *[v & 0xffffffff for v in values])


def text(value):
    raw = value.encode() + b'\0'
    return u(len(raw)) + raw + b'\0' * (-len(raw) % 4)


pending = b''


def dispatch():
    """Reads once and handles every whole message."""
    global pending
    # The keymap arrives as a descriptor, which has to be taken and closed.
    data, fds, _, _ = socket.recv_fds(sock, 65536, 8)
    for fd in fds:
        os.close(fd)
    if not data:
        raise SystemExit(0)
    pending += data
    while len(pending) >= 8:
        obj, word = struct.unpack('<II', pending[:8])
        size = word >> 16
        if len(pending) < size:
            break
        body, pending = pending[8:size], pending[size:]
        if handlers.get(obj):
            handlers[obj](word & 0xffff, body)


found, synced = {}, []


def on_registry(op, body):
    if op == 0:
        name, length = struct.unpack('<II', body[:8])
        found[body[8:8 + length - 1].decode()] = name


registry = new(on_registry)
send(1, 1, u(registry))
send(1, 0, u(new(lambda op, body: synced.append(1))))
while not synced:
    dispatch()


def bind(interface, version, handler=None):
    ident = new(handler)
    send(registry, 0, u(found[interface]) + text(interface) + u(version, ident))
    return ident


compositor = bind('wl_compositor', 4)
shm = bind('wl_shm', 1)
wm_base = bind('xdg_wm_base', 1, lambda op, body: send(wm_base, 3, body[:4]) if op == 0 else None)
presentation = bind('wp_presentation', 1)

# Two buffers, a dark and a light one, so that every frame changes something.
stride = WIDTH * 4
memory = os.memfd_create('probe')
os.write(memory, b'\x30' * (stride * HEIGHT) + b'\x60' * (stride * HEIGHT))
pool = new()
send(shm, 0, u(pool, stride * HEIGHT * 2), [memory])
free = []
buffers = []
for i in range(2):
    def released(op, body, i=i):
        if op == 0:
            free.append(i)
    buffer = new(released)
    send(pool, 0, u(buffer, i * stride * HEIGHT, WIDTH, HEIGHT, stride, 1))
    buffers.append(buffer)
    free.append(i)

surface = new()
send(compositor, 0, u(surface))
configured = []


def on_xdg_surface(op, body):
    if op == 0:
        send(xdg_surface, 4, body[:4])
        configured.append(1)


xdg_surface = new(on_xdg_surface)
send(wm_base, 2, u(xdg_surface, surface))
toplevel = new(lambda op, body: sys.exit(0) if op == 1 else None)
send(xdg_surface, 1, u(toplevel))
send(toplevel, 2, text('probe'))
send(surface, 6)
while not configured:
    dispatch()

frames = []
keys = []


def on_keyboard(op, body):
    if op == 3:
        _, sent_ms, _, state = struct.unpack('<IIII', body[:16])
        if state == 1:
            keys.append(sent_ms)


keyboards = []


def on_seat(op, body):
    # Asking for a keyboard before the seat has one is a protocol error.
    if op == 0 and struct.unpack('<I', body[:4])[0] & 2 and not keyboards:
        keyboards.append(new(on_keyboard))
        send(seat, 1, u(keyboards[0]))


if mode == 'input':
    seat = bind('wl_seat', 1, on_seat)

ready = [1]


def sent_at(sent_ms):
    """The nanosecond time of a millisecond stamp that has wrapped to 32 bits."""
    now_ms = time.monotonic_ns() // 1000000
    return (now_ms - ((now_ms - sent_ms) & 0xffffffff)) * 1000000


def draw(key_ns):
    index = free.pop(0)
    record = [0, 0, key_ns]

    def on_feedback(op, body):
        if op == 1:
            high, low, nsec = struct.unpack('<III', body[:12])
            record[1] = ((high << 32) | low) * 1000000000 + nsec

    send(surface, 1, u(buffers[index], 0, 0))
    send(surface, 9, u(0, 0, WIDTH, HEIGHT))
    send(presentation, 1, u(surface, new(on_feedback)))
    if mode == 'animate':
        def on_frame(op, body):
            ready.append(1)
        send(surface, 3, u(new(on_frame)))
    record[0] = time.monotonic_ns()
    send(surface, 6)
    frames.append(record)


end = time.monotonic() + seconds
draw(0)
ready.clear()
sock.settimeout(0.2)
while time.monotonic() < end:
    try:
        dispatch()
    except TimeoutError:
        pass
    if mode == 'animate' and ready and free:
        ready.clear()
        draw(0)
    elif mode == 'input' and keys and free:
        draw(sent_at(keys.pop(0)))

with open(out, 'w') as result:
    for record in frames:
        result.write('%d %d %d\n' % tuple(record))
