/*
 * sm83dis - disassemble Game Boy (SM83) code from a GBS file or a raw image, with mGBA's decoder.
 *
 * usage: sm83dis file.gbs start end        (GBS: the load address comes from the header)
 *        sm83dis file.bin start end base   (raw image loaded at `base`)
 */
#include <mgba/internal/sm83/decoder.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const unsigned char LEN[256] = {1,3,1,1,1,1,2,1,3,1,1,1,1,1,2,1,2,3,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,3,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,3,1,1,1,1,2,1,2,1,1,1,1,1,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,3,3,3,1,2,1,1,1,3,2,3,3,2,1,1,1,3,1,3,1,2,1,1,1,3,1,3,1,2,1,2,1,1,1,1,1,2,1,2,1,3,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,3,1,1,1,2,1};

int main(int argc, char **argv) {
	if (argc < 4) { fprintf(stderr, "usage: %s file start end [base]\n", argv[0]); return 1; }
	FILE *f = fopen(argv[1], "rb"); if (!f) { perror(argv[1]); return 1; }
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
	unsigned char *b = malloc(n); if (fread(b, 1, n, f) != (size_t) n) return 1; fclose(f);
	unsigned base, skip = 0;
	if (argc > 4) base = strtoul(argv[4], 0, 0);
	else if (n > 0x70 && !memcmp(b, "GBS", 3)) { base = b[6] | b[7] << 8; skip = 0x70; }
	else base = 0;
	unsigned pc = strtoul(argv[2], 0, 0), end = strtoul(argv[3], 0, 0);
	while (pc < end) {
		long o = (long) pc - base + skip;
		if (o < (long) skip || o >= n) break;
		struct SM83InstructionInfo info; memset(&info, 0, sizeof info);
		unsigned start = pc; int k = LEN[b[o]];
		for (int i = 0; i < k && o + i < n; i++) SM83Decode(b[o + i], &info);
		char buf[64]; SM83Disassemble(&info, start + k, buf, sizeof buf);
		printf("%04x: ", start);
		for (int i = 0; i < 3; i++) { if (i < k) printf("%02x ", b[o + i]); else printf("   "); }
		printf(" %s\n", buf);
		pc += k;
	}
	return 0;
}
