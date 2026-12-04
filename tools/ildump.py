# -*- coding: utf-8 -*-
import sys, io, struct
if not getattr(sys.stdout, '_utf8wrapped', False):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stdout._utf8wrapped = True
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
import dnfile
from dncil.cil.body import CilMethodBody
from dncil.cil.body.reader import CilMethodBodyReaderBase

PATH = r"D:\BaiduNetdiskDownload\littleGame\冒険者の宿２本体20231110\Yado2_Data\Managed\Assembly-CSharp.dll"
d = open(PATH,'rb').read()
dn = dnfile.dnPE(PATH)
md = dn.net.mdtables

pe = struct.unpack_from('<I', d, 0x3c)[0]
nsec = struct.unpack_from('<H', d, pe+6)[0]
opt = pe + 24
opt_size = struct.unpack_from('<H', d, pe+20)[0]
magic = struct.unpack_from('<H', d, opt)[0]
dd = opt + (96 if magic == 0x10b else 112)
clr_rva, _ = struct.unpack_from('<II', d, dd + 14*8)
sec = opt + opt_size
def rva2off(rva):
    for i in range(nsec):
        o = sec + i*40
        vsize, vaddr, rawsize, rawptr = struct.unpack_from('<IIII', d, o+8)
        if vaddr <= rva < vaddr + max(vsize, rawsize):
            return rawptr + (rva - vaddr)
clr = rva2off(clr_rva)
md_rva, md_size = struct.unpack_from('<II', d, clr+8)
md_off = rva2off(md_rva)
ver_len = struct.unpack_from('<I', d, md_off+12)[0]
pos = md_off + 16 + ver_len + 2
nstreams = struct.unpack_from('<H', d, pos)[0]; pos += 2
streams = {}
for i in range(nstreams):
    s_off, s_size = struct.unpack_from('<II', d, pos); pos += 8
    e = d.index(b'\x00', pos)
    streams[d[pos:e].decode('latin1')] = (md_off + s_off, s_size)
    pos = (e + 1 + 3) & ~3
US_OFF, US_SIZE = streams['#US']

def read_us(token):
    off = US_OFF + (token & 0x00ffffff)
    b = d[off]
    if b & 0x80 == 0: n, p = b, off+1
    elif b & 0xC0 == 0x80: n, p = ((b & 0x3F) << 8) | d[off+1], off+2
    else: n, p = ((b & 0x1F) << 24) | (d[off+1] << 16) | (d[off+2] << 8) | d[off+3], off+4
    return d[p:p+n-(n % 2)].decode('utf-16-le', 'replace')

def tbl(name):
    return getattr(md, name).rows

def resolve(tok):
    if tok is None: return None
    t = tok.value if hasattr(tok, 'value') else tok
    if isinstance(t, str): return t
    if isinstance(t, float): return f"num {t}"
    if not isinstance(t, int): return repr(t)
    table = (t >> 24) & 0xff
    rid = t & 0x00ffffff
    try:
        if table == 0x70: return repr(read_us(t))
        if table == 0x06:
            r = tbl('MethodDef')[rid-1]; return str(r.Name)
        if table == 0x0A:
            r = tbl('MemberRef')[rid-1]; return f"{r.Class.row.TypeName if hasattr(r.Class,'row') and r.Class.row else '?'}::{r.Name}"
        if table == 0x04:
            r = tbl('Field')[rid-1]; return str(r.Name)
        if table == 0x01:
            r = tbl('TypeRef')[rid-1]; return str(r.TypeName)
        if table == 0x02:
            r = tbl('TypeDef')[rid-1]; return str(r.TypeName)
        if table == 0x2B:
            r = tbl('MethodSpec')[rid-1]; return 'MethodSpec'
    except Exception as e:
        return f"<tbl{table:02x}:{rid}>"
    return f"<tbl{table:02x}:{rid}>"

class R(CilMethodBodyReaderBase):
    def __init__(self, off):
        self.off = off
    def read(self, n):
        v = d[self.off:self.off+n]; self.off += n; return v
    def tell(self): return self.off
    def seek(self, o): self.off = o

def dump(rva, label=''):
    body = CilMethodBody(R(rva2off(rva)))
    print(f"===== RVA {rva:#x} {label}  ilsize={body.size} =====")
    for ins in body.instructions:
        op = ins.opcode
        if isinstance(op, str):
            print(f"  {ins.offset:5d} {op:14s}")
        else:
            r = resolve(ins.operand)
            extra = str(ins.operand) if r is None else ''
            print(f"  {ins.offset:5d} {getattr(op,'name',op)!s:14s} {r}")

if __name__ == '__main__':
    for a in sys.argv[1:]:
        if a.startswith('@'):
            want = a[1:]
            for m in md.MethodDef.rows:
                if str(m.Name) == want:
                    print("### method", want, hex(m.Rva))
                    dump(m.Rva, want)
                    break
        else:
            dump(int(a, 0))
