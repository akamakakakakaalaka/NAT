"""ctypes front for the patched snes9x core (patch_core.py, rip.cpp). One game per process."""
import ctypes as C, os
import numpy as np
CORE = os.environ.get('RIP_CORE', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'core', 'libretro', 'snes9x_libretro.so'))
PORT = np.dtype([('frame', '<u4'), ('pc', '<u4'), ('port', '<u2'), ('val', '<u2')])
CALL = np.dtype([('frame', '<u4'), ('src', '<u4'), ('to', '<u4'), ('a', '<u2'), ('x', '<u2'), ('y', '<u2'), ('mx', 'u1'), ('depth', 'u1')])
KEY = np.dtype([('frame', '<u4'), ('ports', '<u4'), ('voices', '<u4'), ('file', '<u4')])
B, Y, SELECT, START, UP, DOWN, LEFT, RIGHT, A, X, L, R = (1 << k for k in range(15, 3, -1))
SPC = 66048


class Snes:
    def __init__(self, rom):
        self.c = c = C.CDLL(CORE)
        for f in ('rip_ports', 'rip_calls', 'rip_keys', 'rip_files', 'rip_wram', 'rip_aram', 'rip_picture'): getattr(c, f).restype = C.POINTER(C.c_uint8)
        c.rip_pc.restype = C.c_uint32; c.rip_read.argtypes = [C.c_uint32]
        if not c.rip_load(rom.encode()): raise SystemExit('cannot load ' + rom)
        self.rom = open(rom, 'rb').read(); self.n = 0
        self.ram = np.ctypeslib.as_array(c.rip_wram(), (0x20000,)); self.aram = np.ctypeslib.as_array(c.rip_aram(), (0x10000,))

    def run(self, n=1, pad=0): self.c.rip_run(n, pad); self.n += n
    def save(self): n = self.c.rip_state_size(); b = C.create_string_buffer(n); assert self.c.rip_save(b, n); return b
    def load(self, b): assert self.c.rip_restore(b, len(b))
    def log(self, ports=0, calls=0, keys=0, every=1): self.c.rip_log(ports, calls, keys, every)

    def _get(self, f, dt):
        n = C.c_int(); p = f(C.byref(n)); size = n.value if dt is None else n.value * dt.itemsize
        raw = C.string_at(p, size) if size else b''
        return raw if dt is None else np.frombuffer(raw, dt)
    def ports(self): return self._get(self.c.rip_ports, PORT)
    def calls(self): return self._get(self.c.rip_calls, CALL)
    def keys(self): return self._get(self.c.rip_keys, KEY)
    def files(self): r = self._get(self.c.rip_files, None); return [r[k:k + SPC] for k in range(0, len(r), SPC)]
    def spc(self): b = C.create_string_buffer(SPC); self.c.rip_spc(b); return b.raw
    def read(self, a, n=1): return bytes(self.c.rip_read(a + k) for k in range(n))
    def picture(self):
        self.c.rip_video(1); self.run(1); w, h = C.c_int(), C.c_int(); p = self.c.rip_picture(C.byref(w), C.byref(h)); d = np.frombuffer(C.string_at(p, w.value * h.value * 2), '<u2').reshape(h.value, w.value); self.c.rip_video(0)
        return np.stack([(d >> 11) << 3, (d >> 5 & 63) << 2, (d & 31) << 3], -1).astype(np.uint8)

    def call(self, to, a=0, x=0, y=0, wide=True, mx=3, db=-1, d=0, wait=240):
        """run one of the game's own routines out of its idle loop; frames it took, or None"""
        self.c.rip_call(to, int(wide), a, x, y, mx, db, d)
        for k in range(wait):
            self.run(1)
            if self.c.rip_call_state() == 3: return k + 1
        return None
