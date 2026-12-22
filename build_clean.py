#!/usr/bin/env python3
"""
Build cleaned MarioKartWorldConfig NROs: remove World Digital Shop/TV (proprietary)
content, keep the Ounce2NX settings functionality + all license attributions.

Patches:
  TEXT:  0x5f4bc  BL 0xe3e10 -> NOP   (World Digital tab registration in fillTabs)
         0x60d90, 0x61210, 0x617d0 -> RET (install worker/path builders, defense in depth)
  RODATA: zero strings containing "worldigital" / "worldflix" (case-insensitive)
  CONTAINER: drop the 2 NSP records + data (compact variant) OR zero NSP data (fat variant)

Outputs:
  MarioKartWorldConfig.clean.nro      (~3 MB, compact container)
  MarioKartWorldConfig.clean-fat.nro  (~54 MB, identical layout, NSP data zeroed)
"""
import struct, re, sys, hashlib

SRC = 'MarioKartWorldConfig.nro'
OUT_CLEAN = 'MarioKartWorldConfig.clean.nro'
OUT_FAT = 'MarioKartWorldConfig.clean-fat.nro'

data = open(SRC, 'rb').read()
print(f"source: {len(data)} bytes sha256={hashlib.sha256(data).hexdigest()[:16]}")

# ---------- parse NRO header ----------
assert data[0x10:0x14] == b'NRO0'
version, img_size, flags = struct.unpack_from('<III', data, 0x14)
t_off, t_size, ro_off, ro_size, da_off, da_size, bss = struct.unpack_from('<IIIIIII', data, 0x20)
print(f"image_size={img_size:#x} text={t_off:#x}+{t_size:#x} ro={ro_off:#x}+{ro_size:#x} data={da_off:#x}+{da_size:#x} bss={bss:#x}")
assert img_size == 0x268000 and t_size == 0x1D5000 and ro_size == 0x7B000 and da_size == 0x18000

image = bytearray(data[:img_size])
aset = data[img_size:]
assert aset[:4] == b'ASET'
a_version, = struct.unpack_from('<I', aset, 4)
icon_o, icon_s, nacp_o, nacp_s, romfs_o, romfs_s = struct.unpack_from('<QQQQQQ', aset, 8)
print(f"ASET v{a_version}: icon@{icon_o:#x}+{icon_s:#x} nacp@{nacp_o:#x}+{nacp_s:#x} romfs@{romfs_o:#x}+{romfs_s:#x}")
container = bytearray(aset[romfs_o:romfs_o+romfs_s])
assert len(container) == romfs_s == 0x319A33C

# ---------- TEXT patches ----------
NOP = struct.pack('<I', 0xD503201F)
RET = struct.pack('<I', 0xD65F03C0)

# verify + patch tab registration NOP
w, = struct.unpack_from('<I', image, 0x5f4bc)
imm = w & 0x03FFFFFF
if imm & 0x02000000: imm -= 0x04000000
tgt = 0x5f4bc + imm * 4
assert (w >> 26) == 0b100101 and tgt == 0xe3e10, f"unexpected word at 0x5f4bc: {w:#x} -> {tgt:#x}"
image[0x5f4bc:0x5f4c0] = NOP
print("patched 0x5f4bc: BL 0xe3e10 (register WorldDigital tab) -> NOP")

for addr, name in ((0x60d90, 'install worker'), (0x61210, 'build Shop path'), (0x617d0, 'build TV path')):
    w0, = struct.unpack_from('<I', image, addr)
    image[addr:addr+4] = RET
    print(f"patched {addr:#x} ({name}): {w0:#010x} -> RET")

# ---------- RODATA scrub ----------
ro = image[ro_off:ro_off+ro_size]
RO_VA = ro_off
scrubbed = []
pat = re.compile(rb'[\x20-\x7e]{4,}')
for m in pat.finditer(ro):
    s = m.group().decode()
    low = s.lower()
    # NEVER scrub functional paths (sdmc:/... data root etc.) - only UI/brand strings.
    # "sdmc:/switch/kart_worldigital" contains "worldigital" but is the app's data root!
    if s.startswith('sdmc:/'):
        continue
    if 'worldigital' in low or 'worldflix' in low:
        scrubbed.append((m.start(), s))
print(f"\nscrubbing {len(scrubbed)} rodata strings:")
for off, s in scrubbed:
    print(f"  rodata+{off:#x} (VA {RO_VA+off:#x}): {s[:80]!r}")
    # zero the string chars, keep the NUL terminator byte intact
    image[ro_off+off : ro_off+off+len(s)] = b'\x00' * len(s)

# sanity: ensure no accidental damage - count remaining
remaining = sum(1 for m in pat.finditer(image[ro_off:ro_off+ro_size])
                if 'worldigital' in m.group().decode().lower() or 'worldflix' in m.group().decode().lower())
print(f"remaining matches after scrub: {remaining}")

# ---------- byte-diff verification of the image ----------
orig_image = data[:img_size]
diffs = [i for i in range(img_size) if image[i] != orig_image[i]]
allowed = set()
for addr in (0x5f4bc, 0x60d90, 0x61210, 0x617d0):
    allowed.update(range(addr, addr+4))
for off, s in scrubbed:
    allowed.update(range(ro_off+off, ro_off+off+len(s)))
stray = [i for i in diffs if i not in allowed]
print(f"image diffs: {len(diffs)} bytes, all in allowed zones: {not stray}" + (f" STRAY: {[hex(x) for x in stray[:20]]}" if stray else ""))
assert not stray, "unexpected image modifications!"

# ---------- CONTAINER: compact rebuild ----------
SHIFT = 0x312A1B8          # bytes removed (NSP span: 0x200..0x312A3B8)
NSP_NAMES = {b'WorldigitalShop.nsp', b'WorldigitalTV.nsp'}
FILES_AREA_START = 0x312A3B8
TAIL_START = 0x31994B0
IDX_START = 0x3199890
IDX_END = 0x319A33C

# walk index records: {u32 A, i32 B, u64 off, u64 size, i32 C, u32 nlen, name[nlen], pad->align4}
def align4(x): return (x + 3) & ~3

def walk_index(blob):
    pos = IDX_START
    recs = []
    while pos + 0x24 <= IDX_END:
        A, B = struct.unpack_from('<Ii', blob, pos)
        off, size = struct.unpack_from('<QQ', blob, pos+8)
        C, nlen = struct.unpack_from('<iI', blob, pos+0x18)
        if not (0 < nlen < 200):
            break
        name = blob[pos+0x20:pos+0x20+nlen]
        if not all(32 <= c < 127 for c in name):
            break
        recs.append((pos, A, B, off, size, C, nlen, bytes(name)))
        pos += align4(0x20 + nlen)
    return recs, pos

recs, walk_end = walk_index(container)
print(f"\nindex walk: {len(recs)} records, ended at {walk_end:#x} (area end {IDX_END:#x})")
nsp_recs = [r for r in recs if r[7] in NSP_NAMES]
print(f"NSP records to drop: {[(r[7].decode(), hex(r[3]), hex(r[4])) for r in nsp_recs]}")

# check: all non-NSP records have off >= FILES_AREA_START - 0x200... (offsets are relative to 0x200)
bad = [r for r in recs if r[7] not in NSP_NAMES and r[3] < FILES_AREA_START - 0x200]
print(f"non-NSP records before files area (should be none): {len(bad)}")

# build new index area (same record rule: 0x20 header + name, zero-padded to align4)
new_idx = bytearray()
kept = 0
for (pos, A, B, off, size, C, nlen, name) in recs:
    if name in NSP_NAMES:
        continue
    new_off = off - SHIFT
    rec = struct.pack('<Ii', A, B) + struct.pack('<Q', new_off) + struct.pack('<Q', size) + struct.pack('<iI', C, nlen) + name
    new_idx += rec
    while len(new_idx) % 4:
        new_idx += b'\x00'
    kept += 1
print(f"new index: {kept} records, {len(new_idx):#x} bytes (was {IDX_END-IDX_START:#x})")
print("kept files:", [r[7].decode() for r in recs if r[7] not in NSP_NAMES])

# zero the shop/TV banner images (inert data, but shop-branded) - records kept, data destroyed
BANNER_PREFIX = b'wd_banner'
banner_zeroed = []
for (pos, A, B, off, size, C, nlen, name) in recs:
    if name.startswith(BANNER_PREFIX):
        banner_zeroed.append((name.decode(), off, size))
print(f"banner images to zero: {[(n, hex(s)) for n, _, s in banner_zeroed]}")

# new container = header(0x200, descriptors updated) + files area (shifted) + tail metadata (shifted) + new index
hdr = bytearray(container[:0x200])
# descriptors: 4 pairs (size, end) + (index_size, version)
for i in range(4):
    sz, end = struct.unpack_from('<QQ', hdr, i*0x10)
    struct.pack_into('<QQ', hdr, i*0x10, sz, end - SHIFT)
sz5, ver = struct.unpack_from('<QI', hdr, 0x40)  # hmm: 0x40 = size5(u64), 0x48 = version(u64)
struct.pack_into('<Q', hdr, 0x40, len(new_idx))
print(f"header desc5: size {sz5:#x} -> {len(new_idx):#x}, version {ver} kept")

files_area = container[FILES_AREA_START:TAIL_START]
tail_meta = container[TAIL_START:IDX_START]
new_container = bytearray(hdr) + files_area + tail_meta + new_idx
# zero banners in the compact container (offsets are relative to 0x200, already shifted)
for name, off, size in banner_zeroed:
    a = (off - SHIFT) + 0x200
    new_container[a:a+size] = b'\x00' * size
print(f"new container: {len(new_container):#x} bytes (was {len(container):#x}), banners zeroed: {len(banner_zeroed)}")

# ---------- fat variant: same layout, NSP data zeroed ----------
fat = bytearray(container)
fat[0x200:FILES_AREA_START] = b'\x00' * (FILES_AREA_START - 0x200)
for name, off, size in banner_zeroed:   # original coordinates (layout untouched)
    fat[off+0x200:off+0x200+size] = b'\x00' * size
print(f"fat variant: zeroed {FILES_AREA_START-0x200:#x} bytes of NSP data + {len(banner_zeroed)} banners (layout untouched)")

# ---------- assemble NROs ----------
icon_data = aset[icon_o:icon_o+icon_s]
nacp_data = aset[nacp_o:nacp_o+nacp_s]

def build_nro(container_bytes, path):
    new_aset = bytearray()
    new_aset += b'ASET' + struct.pack('<I', a_version)
    new_aset += struct.pack('<QQ', icon_o, icon_s)
    new_aset += struct.pack('<QQ', nacp_o, nacp_s)
    hdr_len = 0x38
    romfs_off = hdr_len + icon_s + nacp_s
    new_aset += struct.pack('<QQ', romfs_off, len(container_bytes))
    assert len(new_aset) == hdr_len, len(new_aset)
    blob = bytearray(image) + new_aset + icon_data + nacp_data + container_bytes
    open(path, 'wb').write(blob)
    print(f"wrote {path}: {len(blob)} bytes ({len(blob)/1e6:.2f} MB) sha256={hashlib.sha256(blob).hexdigest()[:16]}")
    return blob

build_nro(bytes(new_container), OUT_CLEAN)
build_nro(bytes(fat), OUT_FAT)

# ---------- verify: re-parse clean NRO ----------
print("\n=== verification: re-parse clean NRO container ===")
chk = open(OUT_CLEAN, 'rb').read()
assert chk[0x10:0x14] == b'NRO0'
iset = struct.unpack_from('<I', chk, 0x18)[0]
assert iset == 0x268000
c_aset = chk[iset:]
assert c_aset[:4] == b'ASET'
io_, isz, no_, nsz, roo_, ros = struct.unpack_from('<QQQQQQ', c_aset, 8)
c2 = c_aset[roo_:roo_+ros]
assert len(c2) == ros == len(new_container)
# re-walk index of new container (IDX positions shifted)
n_idx_start = 0x200 + len(files_area) + len(tail_meta)
pos = n_idx_start
n = 0
names = []
while pos + 0x24 <= len(c2):
    A, B = struct.unpack_from('<Ii', c2, pos)
    off, size = struct.unpack_from('<QQ', c2, pos+8)
    C, nlen = struct.unpack_from('<iI', c2, pos+0x18)
    if not (0 < nlen < 200): break
    name = c2[pos+0x20:pos+0x20+nlen]
    if not all(32 <= c < 127 for c in name): break
    abs_off = off + 0x200
    assert abs_off + size <= len(c2), f"{name}: beyond container"
    names.append(name.decode())
    n += 1
    pos += align4(0x20 + nlen)
print(f"new container: {n} index records, all ranges valid")
print("files kept:", ", ".join(names[:12]), "...")
assert not any('Worldigital' in x for x in names), "NSP still indexed!"
print("OK: no NSP in new index")

# spot check a license file survived
i = names.index('Ounce2NX.txt')
pos = n_idx_start
for k in range(i):
    A, B = struct.unpack_from('<Ii', c2, pos)
    off, size = struct.unpack_from('<QQ', c2, pos+8)
    C, nlen = struct.unpack_from('<iI', c2, pos+0x18)
    pos += align4(0x20 + nlen)
A, B = struct.unpack_from('<Ii', c2, pos)
off, size = struct.unpack_from('<QQ', c2, pos+8)
C, nlen = struct.unpack_from('<iI', c2, pos+0x18)
content = c2[off+0x200:off+0x200+size]
print(f"Ounce2NX.txt: {size} bytes, starts: {content[:60]!r}")
assert b'Permission is hereby granted' in content or b'MIT' in content
print("\nALL CHECKS PASSED")