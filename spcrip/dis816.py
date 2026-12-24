"""Small 65816 disassembler for LoROM/HiROM images: python3 dis816.py ROM ADDR [lines] [mx] [hi]"""
import sys
M = '''BRK b|ORA dxi|COP b|ORA sr|TSB d|ORA d|ASL d|ORA dil|PHP|ORA #m|ASL A|PHD|TSB a|ORA a|ASL a|ORA l
BPL r|ORA diy|ORA di|ORA siy|TRB d|ORA dx|ASL dx|ORA dily|CLC|ORA ay|INC A|TCS|TRB a|ORA ax|ASL ax|ORA lx
JSR a|AND dxi|JSL l|AND sr|BIT d|AND d|ROL d|AND dil|PLP|AND #m|ROL A|PLD|BIT a|AND a|ROL a|AND l
BMI r|AND diy|AND di|AND siy|BIT dx|AND dx|ROL dx|AND dily|SEC|AND ay|DEC A|TSC|BIT ax|AND ax|ROL ax|AND lx
RTI|EOR dxi|WDM b|EOR sr|MVP mv|EOR d|LSR d|EOR dil|PHA|EOR #m|LSR A|PHK|JMP a|EOR a|LSR a|EOR l
BVC r|EOR diy|EOR di|EOR siy|MVN mv|EOR dx|LSR dx|EOR dily|CLI|EOR ay|PHY|TCD|JML l|EOR ax|LSR ax|EOR lx
RTS|ADC dxi|PER rl|ADC sr|STZ d|ADC d|ROR d|ADC dil|PLA|ADC #m|ROR A|RTL|JMP ind|ADC a|ROR a|ADC l
BVS r|ADC diy|ADC di|ADC siy|STZ dx|ADC dx|ROR dx|ADC dily|SEI|ADC ay|PLY|TDC|JMP indx|ADC ax|ROR ax|ADC lx
BRA r|STA dxi|BRL rl|STA sr|STY d|STA d|STX d|STA dil|DEY|BIT #m|TXA|PHB|STY a|STA a|STX a|STA l
BCC r|STA diy|STA di|STA siy|STY dx|STA dx|STX dy|STA dily|TYA|STA ay|TXS|TXY|STZ a|STA ax|STZ ax|STA lx
LDY #x|LDA dxi|LDX #x|LDA sr|LDY d|LDA d|LDX d|LDA dil|TAY|LDA #m|TAX|PLB|LDY a|LDA a|LDX a|LDA l
BCS r|LDA diy|LDA di|LDA siy|LDY dx|LDA dx|LDX dy|LDA dily|CLV|LDA ay|TSX|TYX|LDY ax|LDA ax|LDX ay|LDA lx
CPY #x|CMP dxi|REP #b|CMP sr|CPY d|CMP d|DEC d|CMP dil|INY|CMP #m|DEX|WAI|CPY a|CMP a|DEC a|CMP l
BNE r|CMP diy|CMP di|CMP siy|PEI di|CMP dx|DEC dx|CMP dily|CLD|CMP ay|PHX|STP|JML indl|CMP ax|DEC ax|CMP lx
CPX #x|SBC dxi|SEP #b|SBC sr|CPX d|SBC d|INC d|SBC dil|INX|SBC #m|NOP|XBA|CPX a|SBC a|INC a|SBC l
BEQ r|SBC diy|SBC di|SBC siy|PEA a|SBC dx|INC dx|SBC dily|SED|SBC ay|PLX|XCE|JSR indx|SBC ax|INC ax|SBC lx'''.replace('\n', '|').split('|')
LEN = dict(b=1, dxi=1, sr=1, d=1, dil=1, a=2, l=3, r=1, diy=1, di=1, siy=1, dx=1, dily=1, ay=2, ax=2, lx=3, mv=2, rl=2, ind=2, indx=2, dy=1, indl=2)
F = dict(b='#${:02x}', dxi='(${:02x},X)', sr='${:02x},S', d='${:02x}', dil='[${:02x}]', a='${:04x}', l='${:06x}', diy='(${:02x}),Y', di='(${:02x})', siy='(${:02x},S),Y', dx='${:02x},X', dily='[${:02x}],Y', ay='${:04x},Y', ax='${:04x},X', lx='${:06x},X', mv='{:04x}', ind='(${:04x})', indx='(${:04x},X)', dy='${:02x},Y', indl='[${:04x}]')


def off(a, hi=False, ex=False):
    if hi: return (a & 0x3fffff) if not ex or a >= 0xc00000 else 0x400000 | (a & 0x3fffff)
    return ((a >> 16 & 0x7f) << 15) | (a & 0x7fff)


def dis(rom, a, n=40, mx=3, hi=False):
    m8, x8 = mx & 2, mx & 1; out = []
    for _ in range(n):
        o = off(a, hi) % len(rom); t = M[rom[o]].split(); md = t[1] if len(t) > 1 else ''
        if md == '#m': k = 1 if m8 else 2; s = '#$%0*x' % (2 * k, int.from_bytes(rom[o + 1:o + 1 + k], 'little'))
        elif md == '#x': k = 1 if x8 else 2; s = '#$%0*x' % (2 * k, int.from_bytes(rom[o + 1:o + 1 + k], 'little'))
        elif md == '#b':
            k = 1; v = rom[o + 1]; s = '#$%02x' % v
            if t[0] == 'SEP': m8, x8 = m8 or v & 0x20, x8 or v & 0x10
            else: m8, x8 = m8 and not v & 0x20, x8 and not v & 0x10
        elif md in ('', 'A'): k = 0; s = md
        elif md in ('r', 'rl'):
            k = LEN[md]; v = int.from_bytes(rom[o + 1:o + 1 + k], 'little', signed=True); s = '$%06x' % (a & 0xff0000 | (a + 1 + k + v) & 0xffff)
        else: k = LEN[md]; s = F[md].format(int.from_bytes(rom[o + 1:o + 1 + k], 'little'))
        out.append('%06x  %-10s %s %s' % (a, rom[o:o + 1 + k].hex(), t[0], s)); a = a & 0xff0000 | (a + 1 + k) & 0xffff
        if t[0] in ('RTS', 'RTL', 'RTI') : out.append('')
    return '\n'.join(out)


if __name__ == '__main__':
    r = open(sys.argv[1], 'rb').read(); print(dis(r, int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40, int(sys.argv[4]) if len(sys.argv) > 4 else 3, len(sys.argv) > 5))
