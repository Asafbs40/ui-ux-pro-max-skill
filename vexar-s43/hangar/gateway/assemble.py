"""Python twin of shim.js assembler(): frame pieces + parity -> JPEG. For the tests' WebRTC clients."""
from gateway import PIECE


class Assembler:
    def __init__(self, emit):
        self.emit, self.id, self.done, self.rebuilt = emit, None, True, 0

    def __call__(self, m):
        if m[0] != 0x31:
            return self.emit(m)
        f, i, n, ln = m[1] | m[2] << 8, m[3], m[4], m[5] | m[6] << 8
        if f != self.id:
            if self.id is not None and (f - self.id) & 0xFFFF >= 0x8000:
                return
            self.id, self.parts, self.done = f, {}, False
        if self.done:
            return
        self.parts[i] = m[8:]
        if len(self.parts) < n:
            return
        self.done = True
        miss = [k for k in range(n) if k not in self.parts]
        if miss:
            x = 0
            for p in self.parts.values():
                x ^= int.from_bytes(p.ljust(PIECE, b"\0"), "little")
            self.parts[miss[0]] = x.to_bytes(PIECE, "little")
            self.rebuilt += 1
        self.emit(b"".join(self.parts[k] for k in range(n))[:ln])
