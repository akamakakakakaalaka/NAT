"""Build a GSF set that plays songs on the Ochiai driver using the Magical Houshin rip as the host.

The set needs the Magical Houshin GSF library (AGB-AJOJ-JPN.gsflib) next to it; nothing from
the game is copied into the set.
  * <name>.gsflib  : one program block at ARCHIVE_ADDR holding one sound archive per song,
                     _lib = AGB-AJOJ-JPN.gsflib
  * NN.minigsf     : the boot stub at 0x0800A660, rewritten to register song NN's archive
                     instead of the game's and to play its BGM 0

Stub (replaces the rip's "register resource 0, play song" code):
  A660 ldr r0,=ARCHIVE ; A662 bl 0x08049104 (register archive) ; A666 movs r0,#0 ;
  A668 bl 0x080098E4 (the game's follow-up call) ; A66C movs r0,#song ; A66E bl 0x08007F98 (play) ;
  A672 svc 2 ; A674 b A672 ; A678 .word ARCHIVE (first chunk size)
"""
import os, struct, zlib

HOST_LIB = 'AGB-AJOJ-JPN.gsflib'
ARCHIVE_ADDR = 0x08800000
STUB_ADDR = 0x0800A660


def thumb_bl(src, dst):
    off = dst - (src + 4)
    assert -0x400000 <= off < 0x400000 and off % 2 == 0
    off &= 0x7FFFFF
    return struct.pack('<HH', 0xF000 | (off >> 12), 0xF800 | ((off >> 1) & 0x7FF))


def stub(song, archive=ARCHIVE_ADDR):
    a = STUB_ADDR
    code = struct.pack('<H', 0x4800 | ((a + 0x18 - ((a + 4) & ~3)) >> 2))      # ldr r0,[pc,#..]
    code += thumb_bl(a + 2, 0x08049104)
    code += struct.pack('<H', 0x2000)                                          # movs r0,#0
    code += thumb_bl(a + 8, 0x080098E4)
    code += struct.pack('<H', 0x2000 | song)                                   # movs r0,#song
    code += thumb_bl(a + 0xE, 0x08007F98)
    code += struct.pack('<HHH', 0xDF02, 0xE7FD, 0x0000)                        # svc 2 ; b . -2 ; pad
    code += struct.pack("<I", archive)
    assert len(code) == 0x1C
    return code


def archive(bgm, se=b'', waves=b'', macro0=b'', macro1=b'', samples0=(), samples1=()):
    """bgm: list of song blobs (each starts with its u16 size). samples: list of (rate, int8 bytes)."""
    def chunk(data):
        data = bytes(data)
        while len(data) % 4: data += b'\0'
        return struct.pack('<I', len(data)) + data
    def songs(lst):
        out = b''
        for s in lst:
            if len(s) % 2: s = s + b'\0'
            assert struct.unpack('<H', s[:2])[0] == len(s)
            out += s
        return out + b'\0\0'
    def bank(lst):
        """records [u32 size incl. header][u16 rate][int8 data], each padded to an even size
        (the driver steps to the next record by size), ended by a zero size."""
        out = b''
        for rate, pcm in lst:
            pcm = bytes(pcm) + (b'\0' if len(pcm) % 2 else b'')
            out += struct.pack('<IH', 6 + len(pcm), rate) + pcm
        return out + b'\0\0\0\0'
    se_data = songs(se) if isinstance(se, list) else (se or b'\0\0')
    return chunk(songs(bgm)) + chunk(se_data) + chunk(waves) + \
        chunk(macro0) + chunk(macro1) + chunk(bank(samples0)) + chunk(bank(samples1))


def psf(path, offset, data, tags):
    prog = zlib.compress(struct.pack('<III', 0x08000000, offset, len(data)) + bytes(data), 9)
    tag = ('[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items())).encode('utf-8')
    with open(path, 'wb') as f:
        f.write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog + tag)


def write_set(outdir, name, archives, titles, common_tags, lengths=None, host_lib_dir=None):
    """archives: one sound archive per song (each holding that song as BGM 0 and its own banks: the
    driver registers at most 128 samples per bank, so a shared archive cannot hold a whole set).
    They are packed back to back (4-byte aligned) from ARCHIVE_ADDR into one gsflib.
    titles: song titles. lengths: list of (length_s, fade_s) or None."""
    os.makedirs(outdir, exist_ok=True)
    lib = f'{name}.gsflib'
    blob, addrs = b'', []
    for a in archives:
        addrs.append(ARCHIVE_ADDR + len(blob))
        blob += a + bytes(-len(a) % 4)
    psf(os.path.join(outdir, lib), ARCHIVE_ADDR, blob, {'_lib': HOST_LIB})
    if host_lib_dir:
        src = os.path.join(host_lib_dir, HOST_LIB); dst = os.path.join(outdir, HOST_LIB)
        if not os.path.exists(dst): os.symlink(os.path.abspath(src), dst)
    files = []
    for i, t in enumerate(titles):
        tags = dict(common_tags); tags['_lib'] = lib; tags['title'] = t; tags['track'] = str(i + 1)
        if lengths and lengths[i]:
            L, fd = lengths[i]
            tags['length'] = f'{int(L // 60)}:{L % 60:06.3f}'; tags['fade'] = str(fd)
        fn = f'{i + 1:02d} - {t}.minigsf'.replace('/', '-')
        psf(os.path.join(outdir, fn), STUB_ADDR, stub(0, addrs[i]), tags)
        files.append(fn)
    with open(os.path.join(outdir, '!playlist.m3u'), 'w', encoding='utf-8') as f:
        f.write(''.join(x + '\n' for x in files))
    return files
