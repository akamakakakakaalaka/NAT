#!/usr/bin/env python3
"""The sounds: samples of the four measured Natsume games (by the hash of their data), their loudness targets,
the drum kits, the noise-channel scripts, and the square/wave settings measured in those games' songs."""

# name: (sample hash, loudness target = loudest 100 ms RMS in s8 units at full volume, semitones the label root is off)
LEAD = 1.2                    # the tune stands 1-2 dB higher over the squares than in the average song of the four games
PCM = {
    # Medarot Navi
    'saw': ('e7446591d1', 18), 'organ': ('d6e9d73c27', 15), 'organ1': ('1482a4a7d4', 17), 'organ2': ('edc4fe1745', 16), 'strings': ('1e408943eb', 17),
    'strlow': ('0ddfd248a4', 15), 'trumpet': ('a46a0feebf', 17), 'bagpipe': ('89d7f9a86b', 17), 'nylon': ('883f01a36c', 22), 'epiano': ('e45af2623b', 15),
    'sbrass2': ('869dfcc481', 15), 'pianol': ('4ab2822912', 17), 'vibes': ('a6799454a3', 19),
    # Medabots AX
    'axsaw': ('62f8beee3e', 18), 'axsaw2': ('09a0df354e', 21), 'sitar': ('2ff88c1175', 19), 'sbass': ('5491613e08', 23), 'sbrass': ('7880b1938f', 19), 'axstr': ('675cbbaaeb', 18),
    'axbrass': ('defc1716d1', 16), 'mtom': ('21e6279596', 22), 'crystal': ('ce5b11f8a7', 16), 'axtrp': ('a88dbd9bc5', 18),
    # Hachiemon
    'steel': ('b8d8f0e632', 19), 'steel2': ('7dc3ecf3c1', 20), 'shami': ('f2d206987f', 17), 'brass': ('6587b77267', 14), 'brassl': ('85c989ed4f', 16), 'hstr': ('cd23038672', 18),
    'hstrhi': ('c6a2c235bb', 13), 'odgt': ('5aac784629', 14), 'hharp': ('4fc8762e42', 18), 'violin': ('25f0a30381', 14), 'agogo': ('31c65c6405', 18), 'hstr2': ('7738541329', 16),
    # Keitai Denjuu Telefang 2
    'saw2': ('2a4c4fcc71', 19), 'saw3': ('2f6a26d96d', 19), 'sbrass3': ('1ddec9b7c0', 19), 'sax': ('c117ce542d', 17), 'flute': ('2c3fa00aa8', 19), 'celesta': ('d9ecb569a4', 19),
    'xylo': ('6dceaef66b', 20), 'marimba': ('f2d6a7223f', 24), 'harp': ('daea4c438a', 22), 'pizz': ('8c5fc7406a', 20), 'piano': ('24e4ec5079', 19), 'piano2': ('f6deb19fbe', 20),
    'bassoon': ('49d5d72ed2', 19), 'dulc': ('b1170bcf33', 19), 'cgtr': ('4df6b2854a', 16), 'chiff': ('2638ece062', 21), 'tub': ('83e257fc9c', 17), 'ohit': ('84548c0d12', 24),
    'fbass': ('30fe7e5772', 24), 'tbass': ('038effef32', 20), 'odgt2': ('08d0fdca07', 16), 'epiano2': ('a70b33c090', 17),
}
# held (looping) sounds get the games' own late vibrato; one-shots have the envelope switched off, like in the games
HELD = {'saw', 'saw2', 'saw3', 'axsaw', 'axsaw2', 'trumpet', 'axtrp', 'sax', 'flute', 'chiff', 'bagpipe', 'sbrass', 'sbrass2', 'sbrass3', 'sitar', 'odgt2'}
KEYB = {'organ', 'organ1', 'organ2', 'strings', 'strlow', 'nylon', 'epiano', 'vibes', 'axstr', 'fbass'}
MEL = {k: dict(ins=k, env=(0, 0, 0, 1) if k in HELD | KEYB else None, vib=(28, 37) if k in HELD else (0, 0), level=15) for k in PCM}

# drums: name -> (hash, peak target, native key)
DRUM = {'hk': ('0e520c70bd', 74, 36), 'hk2': ('ac7fd5b8c2', 78, 35), 'hs': ('e65a20ff6a', 90, 38), 'hs2': ('ee552885ee', 72, 40), 'tom': ('4cd52cf293', 74, 50),
        'bongoh': ('a63b9f59bc', 66, 51), 'bongol': ('40c69f6d94', 70, 52), 'conga': ('2210f38154', 74, 53),
        'axk': ('931f5fa778', 88, 35), 'axs': ('a6bd7ac140', 88, 40), 'axs2': ('74659ae8df', 96, 49), 'chat': ('a2d274b963', 33, 42), 'ohat': ('1440db81ad', 38, 46),
        'tk': ('8aa855d257', 76, 36), 'tk2': ('ce58f7b523', 82, 35), 'ts': ('1e997f3593', 82, 38), 'ts2': ('f50eeaf785', 78, 40), 'stick': ('78d0a26b39', 66, 37), 'clap': ('ffedfa4c1e', 62, 39),
        'splash': ('cfb6f53e76', 56, 55), 'wood': ('ba8756433d', 60, 51), 'bell': ('6e2c01dcfd', 56, 52),
        'nk': ('f868d646e5', 74, 36), 'nk2': ('e15f3a83fa', 78, 35), 'ns': ('d19986f0fa', 76, 38), 'ns2': ('83bc6a833b', 74, 40)}
# kit keys: key -> (drum name, semitones from its own pitch)
KEYS = {24: ('hk', 0), 25: ('hk2', 0), 26: ('hs', 0), 27: ('hs2', 0), 28: ('axk', 0), 29: ('axs', 0), 30: ('axs2', 0), 31: ('tk', 0), 32: ('tk2', 0), 33: ('ts', 0), 34: ('ts2', 0),
        35: ('nk2', 0), 36: ('nk', 0), 37: ('stick', 0), 38: ('ns', 0), 39: ('clap', 0), 40: ('ns2', 0), 43: ('tom', -7), 45: ('tom', -5), 47: ('tom', -3), 50: ('tom', 0),
        51: ('bongoh', 0), 52: ('bongol', 0), 53: ('conga', 0), 54: ('bell', 0), 55: ('splash', 0), 56: ('wood', 0), 57: ('wood', 4), 58: ('chat', 0), 59: ('ohat', 0), 60: ('conga', -5), 41: ('tom', -9)}
COMMON = dict(t=50, u=47, v=45, w=43, x=41, b=51, B=52, c=53, C=60, p=37, P=39, z=55, j=54, W=56, Y=57, h=58, o=59)
KIT = {'hachi': dict(COMMON, k=24, K=25, s=26, S=27), 'ax': dict(COMMON, k=28, K=28, s=29, S=30), 'tf2': dict(COMMON, k=31, K=32, s=33, S=34), 'navi': dict(COMMON, k=36, K=35, s=38, S=40)}

# noise scripts: E1 n = frames per step, E2 n = NR43, D0-DF level (one per step), FF end. 42/44/46 are laid out like Hachiemon's hats.
def _scr(*steps):
    o = []
    for x in steps:
        o += [0xE1, x[0], 0xE2, x[1]] + [0xD0 | v for v in x[2:]]
    return o + [0xFF]
NOISE = {70: _scr((1, 0x11, 6), (1, 0x10, 3, 1)), 71: _scr((1, 0x13, 6), (1, 0x11, 3, 1)), 72: _scr((1, 0x13, 8), (6, 0x11, 4, 2), (4, 0x11, 1)),       # hat, pedal, open
         73: _scr((1, 0x11, 3), (1, 0x10, 2, 1)), 74: _scr((1, 0x12, 2, 4), (2, 0x11, 3, 1)), 75: _scr((2, 0x23, 11), (4, 0x22, 8, 7, 6, 5), (7, 0x21, 4, 3, 2, 1)),   # soft hat, shaker, crash
         76: _scr((1, 0x43, 9), (1, 0x33, 7, 5, 4), (2, 0x32, 2, 1)), 77: _scr((1, 0x11, 5), (3, 0x11, 3, 2, 2, 1)), 78: _scr((1, 0x33, 6), (1, 0x32, 4, 2, 1))}        # snare hiss, ride, ghost snare
NZ = dict(h=70, p=71, o=72, q=73, s=74, z=75, n=76, r=77, g=78)


# ---------------------------------------------------------------- PSG settings, as the four games set them (see README)
def P(duty=None, env=(17, 19, 2, 18), level=8, vib=(0, 0), echo=0, fine=0, wave=1):
    d = dict(env=env, level=level, vib=vib, echo=echo, fine=fine, wave=wave)
    if duty is not None: d['duty'] = duty
    return d
PSG = {
    'bass': P(2, (17, 19, 2, 18), 12), 'bass75': P(3, (17, 22, 3, 19), 11), 'basss': P(2, (17, 19, 5, 34), 11), 'bassp': P(2, (17, 20, 2, 18), 11), 'basse': P(2, (17, 19, 2, 18), 12, echo=5),
    'h25': P(1, (17, 19, 2, 18), 8, (18, 36), 7), 'h50': P(2, (17, 19, 2, 18), 8, (18, 36), 7), 'h12': P(0, (17, 18, 2, 18), 8, (18, 36), 8), 'h75': P(3, (17, 19, 3, 19), 7, (18, 36), 7),
    'c25': P(1, (17, 18, 2, 18), 7, echo=8), 'c50': P(2, (17, 18, 1, 17), 7, echo=6), 'c12': P(0, (17, 18, 1, 17), 7, echo=6), 'c75': P(3, (17, 18, 2, 18), 6, echo=5),
    'a12': P(0, (17, 18, 1, 17), 6), 'a25': P(1, (17, 18, 1, 17), 6), 'a50': P(2, (17, 18, 1, 17), 6), 'a75': P(3, (17, 18, 1, 17), 5),
    'l25': P(1, (17, 19, 2, 18), 10, (18, 36), 8), 'l12': P(0, (17, 19, 2, 18), 10, (18, 36), 8), 'l50': P(2, (17, 19, 2, 18), 10, (18, 36), 8), 'l75': P(3, (17, 19, 2, 18), 9, (18, 36), 8),
    'd25': P(1, (17, 18, 1, 17), 5, (18, 36), 0, 1), 'd12': P(0, (17, 18, 1, 17), 5, (18, 36), 0, 1), 'd50': P(2, (17, 18, 1, 17), 4, (18, 36), 0, 1),
    'w': P(None, (0, 0, 3, 18), 15, (18, 36), 8), 'w2': P(None, (0, 0, 3, 18), 11, (18, 36), 8), 'w3': P(None, (0, 0, 2, 18), 7, (18, 36), 8), 'wst': P(None, (0, 0, 2, 18), 15, echo=7),
    'wst2': P(None, (0, 0, 2, 18), 11, echo=7), 'wa': P(None, (0, 0, 1, 17), 11), 'wa1': P(None, (0, 0, 1, 17), 15), 'wa3': P(None, (0, 0, 1, 17), 7), 'wb': P(None, (0, 0, 3, 19), 15), 'wpad': P(None, (0, 0, 4, 19), 11, (18, 36), 5),
}
for _k in ('d25', 'd12', 'd50'): PSG[_k]['copy'] = True
