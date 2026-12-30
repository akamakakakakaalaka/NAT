"""How each of the four games starts a song: small start-up programs for emu/snsf.c (STUB=...). Addresses found in the games' own code."""
J=lambda a:bytes([0x22,a&255,a>>8&255,a>>16]); L=lambda v:bytes([0xa9,v]); Z=lambda a:bytes([0x85,a]); GO=bytes([0x8d,0xfe,0x21])      # jsl a / lda #v / sta a / "song starts now"
HEAD=bytes.fromhex('78 18 fb c230 a90000 5b a9ff01 1b e230 a900 48 ab 9c0042')                                                          # interrupts off, native mode, stack 01ff, bank 0
def frames(*calls):
    """call the game's own music step in every video frame; calls = one entry per step: call when frame & mask == 0"""
    o=bytes.fromhex('ad1242 30fb ad1242 10fb')                                                               # wait until the picture starts, then until it ends
    for a,m in calls: o+=(bytes([0xaf,0,0xf0,0x7f,0x29,m,0xd0,4]) if m else b'')+J(a)
    o+=bytes.fromhex('af00f07f 1a 8f00f07f'); return o+bytes([0x80,256-len(o)-2])
def dummies(bank,song,fast=0): return 0,HEAD+J(0x9d844b)+L(0)+Z(0xe6)+L(0x80)+Z(0xe7)+L(0x19)+Z(0xe8)+J(0x9d844f)+(L(1)+Z(0xe6)+J(0x9d8457))+(L(bank)+Z(0xe6)+J(0x9d8457) if bank>1 else b'')+L(song)+Z(0xe6)+GO+J(0x9d843b)+frames((0x9d8447,0),*([(0x9d8447,fast)] if fast else []))
def bond(song,alt=0): return 0,HEAD+J(0x02f018)+L(0)+Z(0xdb)+L(0x80)+Z(0xdc)+L(0x0f)+Z(0xdd)+J(0x02f020)+(L(0)+Z(0xdb)+L(0xe1)+Z(0xdc)+L(0x0e)+Z(0xdd)+J(0x02f024) if alt else b'')+L(song)+Z(0xdb)+GO+J(0x02f008)+frames((0x02f010,0))
def carmen(ptr): return 3,bytes.fromhex('a900 48 ab')+J(0x00928a)+L(ptr&255)+Z(0x0c)+L(ptr>>8&255)+Z(0x0d)+L(ptr>>16)+Z(0x0e)+L(0)+Z(0x0f)+GO+J(0x009240)+bytes([0x58,0x80,0xfe])
def california(song):
    w=bytes.fromhex('e220 ad1242 30fb ad1242 10fb c230')+J(0x02a7e1); return 0,HEAD+bytes.fromhex('c230')+J(0x02aaf2)+GO.replace(b'\x8d',b'\x8f')+b'\0'+bytes([0xa9,song,0,0xa2,1,0])+J(0x02a827)+w+bytes([0x80,256-len(w)-2])
