# -*- coding: utf-8 -*-
"""Load PE / CLR metadata for an arbitrary Assembly-CSharp.dll."""
import sys, io, os, struct
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
import dnfile
from dncil.cil.body.reader import CilMethodBodyReaderBase

def load(path):
    class M: pass
    m = M()
    m.path = path
    d = open(path, "rb").read()
    m.d = d

    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    opt = pe + 24
    opt_size = struct.unpack_from("<H", d, pe + 20)[0]
    magic = struct.unpack_from("<H", d, opt)[0]
    dd = opt + (96 if magic == 0x10B else 112)
    clr_rva = struct.unpack_from("<I", d, dd + 14 * 8)[0]
    sec = opt + opt_size

    def rva2off(rva):
        for i in range(nsec):
            o = sec + i * 40
            vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", d, o + 8)
            if vaddr <= rva < vaddr + max(vsize, rawsize):
                return rawptr + (rva - vaddr)
        raise ValueError("bad rva 0x%x" % rva)

    m.rva2off = rva2off
    clr = rva2off(clr_rva)
    md_rva, md_size = struct.unpack_from("<II", d, clr + 8)
    md_off = rva2off(md_rva)

    ver_len = struct.unpack_from("<I", d, md_off + 12)[0]
    pos = md_off + 16 + ver_len + 2
    nstreams = struct.unpack_from("<H", d, pos)[0]; pos += 2
    streams = {}
    for _ in range(nstreams):
        s_off, s_size = struct.unpack_from("<II", d, pos); pos += 8
        e = d.index(b"\x00", pos)
        streams[d[pos:e].decode("latin1")] = (md_off + s_off, s_size)
        pos = (e + 1 + 3) & ~3

    m.US_OFF, m.US_SIZE = streams["#US"]
    m.MD_OFF = md_off
    m.md = dnfile.dnPE(path).net.mdtables

    class Reader(CilMethodBodyReaderBase):
        def __init__(self, off): self.off = off
        def read(self, n):
            v = d[self.off:self.off + n]; self.off += n; return v
        def tell(self): return self.off
        def seek(self, o): self.off = o

    m.R = lambda off: Reader(off)
    return m
