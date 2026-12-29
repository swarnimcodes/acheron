"""A game's view of the mouse: SDL takes it in relative mode, which locks the pointer.
Prints the movement it is told about, and where SDL believes the pointer is."""
import ctypes, sys, time

sdl = ctypes.CDLL('libSDL2-2.0.so.0')
sdl.SDL_CreateWindow.restype = ctypes.c_void_p
sdl.SDL_GetWindowSurface.restype = ctypes.c_void_p

class Event(ctypes.Union):
    class Motion(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint32) for n in ('type', 'timestamp', 'window', 'which', 'state')] + \
                   [(n, ctypes.c_int32) for n in ('x', 'y', 'xrel', 'yrel')]
    _fields_ = [('type', ctypes.c_uint32), ('motion', Motion), ('pad', ctypes.c_uint8 * 56)]

sdl.SDL_Init(0x20)  # video
window = ctypes.c_void_p(sdl.SDL_CreateWindow(b'grab', 0, 0, 400, 300, 0))
sdl.SDL_GetWindowSurface(window)
sdl.SDL_UpdateWindowSurface(window)
event, total, end, locked = Event(), [0, 0], time.time() + float(sys.argv[1]), False
while time.time() < end:
    while sdl.SDL_PollEvent(ctypes.byref(event)):
        if event.type == 0x400:  # mouse motion
            total[0] += event.motion.xrel
            total[1] += event.motion.yrel
            print('motion rel', event.motion.xrel, event.motion.yrel, 'at', event.motion.x, event.motion.y, flush=True)
    if not locked and time.time() > end - float(sys.argv[1]) + 2:
        locked = True
        print('relative mode', sdl.SDL_SetRelativeMouseMode(1), flush=True)
    sdl.SDL_UpdateWindowSurface(window)
    time.sleep(0.02)
print('total', *total, flush=True)
