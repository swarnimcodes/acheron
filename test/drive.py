"""Drives a compositor with a virtual keyboard and pointer: drive.py SCRIPT.

The display is $WAYLAND_DISPLAY. Each line of SCRIPT is one of
  sleep S | move X Y | press left|right | release left|right | click X Y
  mods MASK (1 shift, 4 ctrl, 8 alt, 64 super) | key EVDEV_CODE | down/up EVDEV_CODE | shot FILE
  run SHELL COMMAND
"""
import os, socket, struct, subprocess, sys, time

s = socket.socket(socket.AF_UNIX)
s.connect(os.path.join(os.environ['XDG_RUNTIME_DIR'], os.environ['WAYLAND_DISPLAY']))

def send(obj, op, payload=b'', fds=()):
    message = struct.pack('<II', obj, (8 + len(payload)) << 16 | op) + payload
    socket.send_fds(s, [message], list(fds)) if fds else s.sendall(message)

def u(*a):
    return struct.pack('<%dI' % len(a), *a)

def text(t):
    b = t.encode() + b'\0'
    return u(len(b)) + b + b'\0' * (-len(b) % 4)

send(1, 1, u(2))
send(1, 0, u(3))
buffer, found, done = b'', {}, False
while not done:
    buffer += s.recv(4096)
    while len(buffer) >= 8:
        obj, word = struct.unpack('<II', buffer[:8])
        size = word >> 16
        if len(buffer) < size:
            break
        body, buffer = buffer[8:size], buffer[size:]
        if obj == 2 and word & 0xffff == 0:
            name, n = struct.unpack('<II', body[:8])
            found[body[8:8 + n - 1].decode()] = name
        if obj == 3:
            done = True

def bind(interface, ident):
    send(2, 0, u(found[interface]) + text(interface) + u(1, ident))

bind('wl_seat', 4)
bind('zwlr_virtual_pointer_manager_v1', 5)
send(5, 0, u(4, 6))
bind('zwp_virtual_keyboard_manager_v1', 7)
send(7, 0, u(4, 8))
keymap = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keymap.xkb'), 'rb').read() + b'\0'
fd = os.memfd_create('keymap')
os.write(fd, keymap)
send(8, 0, u(1, len(keymap)), [fd])

def now():
    return int(time.monotonic() * 1000) & 0xffffffff

def move(x, y):
    send(6, 1, u(now(), x, y, 1280, 720))
    send(6, 4)

def relative(dx, dy):
    # Movement as a mouse reports it, in 24.8 fixed point.
    send(6, 0, struct.pack('<Iii', now(), dx * 256, dy * 256))
    send(6, 4)

def button(name, state):
    send(6, 2, u(now(), {'left': 272, 'right': 273}[name], state))
    send(6, 4)

for line in open(sys.argv[1]):
    words = line.split()
    if not words or words[0].startswith('#'):
        continue
    verb, rest = words[0], words[1:]
    if verb == 'sleep':
        time.sleep(float(rest[0]))
    elif verb == 'move':
        move(int(rest[0]), int(rest[1]))
    elif verb == 'rel':
        relative(int(rest[0]), int(rest[1]))
    elif verb == 'click':
        move(int(rest[0]), int(rest[1]))
        time.sleep(0.05)
        button('left', 1)
        time.sleep(0.05)
        button('left', 0)
    elif verb in ('press', 'release'):
        button(rest[0], 1 if verb == 'press' else 0)
    elif verb == 'mods':
        send(8, 2, u(int(rest[0]), 0, 0, 0))
    elif verb == 'key':
        for state in (1, 0):
            send(8, 1, u(now(), int(rest[0]), state))
            time.sleep(0.02)
    elif verb in ('down', 'up'):
        send(8, 1, u(now(), int(rest[0]), 1 if verb == 'down' else 0))
    elif verb == 'run':
        subprocess.run(line.split(None, 1)[1], shell=True, check=False)
    elif verb == 'shot':
        time.sleep(0.4)
        subprocess.run(['timeout', '10', 'grim', rest[0]], check=False)
    time.sleep(0.05)
