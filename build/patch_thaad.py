import sys, zlib
base, ubi, out = sys.argv[1], sys.argv[2], sys.argv[3]
OFF=0x360040; TRAILER=0x54
d=bytearray(open(base,"rb").read())
u=open(ubi,"rb").read()
total=len(d)
region=total-TRAILER-OFF
if len(u) > region:
    tail=u[region:]
    if any(b!=0xFF for b in tail):
        sys.exit("ABORT: UBI (%d) exceeds region (%d) with NON-FF data -> rootfs too big"%(len(u),region))
    u=u[:region]
elif len(u) < region:
    u=u+b"\xff"*(region-len(u))   # pad erased space; UBI autoresize grows on boot
d[OFF:OFF+region]=u
assert len(d)==total, "size drift %d != %d"%(len(d),total)
crc=(zlib.crc32(bytes(d[:total-20]))&0xffffffff)^0xffffffff
d[total-20:total-16]=crc.to_bytes(4,"big")
open(out,"wb").write(bytes(d))
print("OK size=%d region=%d ubi_padded_to=%d crc=%s"%(len(d),region,len(u),hex(crc)))
