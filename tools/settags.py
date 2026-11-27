#!/usr/bin/env python3
"""Rewrite the [TAG] block of PSF/GSF files.

usage: settags.py file.minigsf key=value [key=value ...]
       settags.py --timing timing.tsv [--cap SECONDS] [extra key=value ...]   (applies length/fade from time_natsume.py output;
                                                               with --cap, a looping song whose intro + 2 loops exceeds
                                                               the cap is cut to intro + 1 loop;
                                                               files are looked up next to the .tsv's 'dir' column or cwd)
Existing tags are kept unless overridden; '_lib' is always preserved.
"""
import os, re, struct, sys


def read(path):
    b = open(path, 'rb').read()
    rl, pl = struct.unpack('<II', b[4:12])
    head, t = b[:16 + rl + pl], b[16 + rl + pl:]
    tags = {}
    if t[:5] == b'[TAG]':
        for k, v in re.findall(r'^\s*([^=\n]+?)\s*=(.*)$', t[5:].decode('utf-8', 'replace'), re.M):
            tags[k] = v
    return head, tags


def write(path, head, tags):
    order = ['_lib'] + [k for k in tags if k != '_lib']
    body = ''.join(f'{k}={tags[k]}\n' for k in order if k in tags)
    open(path, 'wb').write(head + b'[TAG]' + body.encode('utf-8'))


def main():
    a = sys.argv[1:]
    if a and a[0] == '--timing':
        tsv, rest = a[1], a[2:]
        cap = None
        if rest[:1] == ['--cap']:
            cap, rest = float(rest[1]), rest[2:]
        extra = dict(x.split('=', 1) for x in rest)
        d = os.path.dirname(tsv)
        for line in open(tsv):
            cols = line.rstrip('\n').split('\t')
            f, kind, intro, loop, length, fade = cols[:6]
            start = cols[6] if len(cols) > 6 else '-'
            if length == '-':
                continue
            p = f if os.path.exists(f) else os.path.join(d, f)
            head, tags = read(p)
            ln = float(length)
            if cap and kind == 'loop' and ln > cap:
                ln = float(intro) + float(loop)
            tags.update(extra, length=f'{ln:.3f}', fade=fade)
            if start != '-' and float(start) > 1.0:      # long boot lead-in: let gsf2wav skip it
                tags['skip'] = f'{max(0.0, float(start) - 0.1):.3f}'
            write(p, head, tags)
        return
    p, kv = a[0], dict(x.split('=', 1) for x in a[1:])
    head, tags = read(p)
    tags.update(kv)
    write(p, head, tags)


if __name__ == '__main__':
    main()
