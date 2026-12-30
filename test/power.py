#!/usr/bin/env python3
"""Turns every screen off or on, through wlr-output-power-management: power.py off|on."""
import os, socket, struct, sys

s = socket.socket(socket.AF_UNIX)
s.connect(os.path.join(os.environ['XDG_RUNTIME_DIR'], os.environ['WAYLAND_DISPLAY']))
buffer = b''


def send(obj, opcode, body=b''):
    s.sendall(struct.pack('<II', obj, ((8 + len(body)) << 16) | opcode) + body)


def messages(until):
    """Events up to the `done` of the sync callback `until`."""
    global buffer
    while True:
        while len(buffer) >= 8:
            obj, word = struct.unpack_from('<II', buffer)
            size = word >> 16
            if len(buffer) < size:
                break
            body, buffer = buffer[8:size], buffer[size:]
            yield obj, word & 0xffff, body
            if obj == until:
                return
        more = s.recv(4096)
        if not more:
            sys.exit('the compositor closed the connection')
        buffer += more


def text(word):
    data = word.encode() + b'\0'
    return struct.pack('<I', len(data)) + data + b'\0' * (-len(data) % 4)


send(1, 1, struct.pack('<I', 2))
send(1, 0, struct.pack('<I', 3))
globals_ = []
for obj, opcode, body in messages(3):
    if obj == 2 and opcode == 0:
        name, length = struct.unpack_from('<II', body)
        globals_.append((name, body[8:8 + length - 1].decode()))
next_id = 4


def bind(name, interface):
    global next_id
    send(2, 0, struct.pack('<I', name) + text(interface) + struct.pack('<II', 1, next_id))
    next_id += 1
    return next_id - 1


outputs = [bind(n, i) for n, i in globals_ if i == 'wl_output']
managers = [bind(n, i) for n, i in globals_ if i == 'zwlr_output_power_manager_v1']
if not managers:
    sys.exit('no output power management')
for output in outputs:
    power = next_id
    next_id += 1
    send(managers[0], 0, struct.pack('<II', power, output))
    send(power, 0, struct.pack('<I', 1 if sys.argv[1] == 'on' else 0))
done = next_id
send(1, 0, struct.pack('<I', done))
for obj, opcode, body in messages(done):
    if obj == 1 and opcode == 0:
        sys.exit('protocol error')
