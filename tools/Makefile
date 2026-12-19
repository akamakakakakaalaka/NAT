gsf2wav: gsf2wav.c
	$(CC) -O2 -Wall -o $@ $< -lmgba -lz -lm
gbarun: gbarun.c
	$(CC) -O2 -Wall -o $@ $< -lmgba -lz
gbs2wav: gbs2wav.c
	$(CC) -O2 -Wall -o $@ $< -lmgba -lz
sm83dis: sm83dis.c
	$(CC) -O2 -Wall -o $@ $< -lmgba
gsfcov: gsfcov.c gsf2wav.c
	$(CC) -O2 -w -o $@ $< -lmgba -lz -lm
all: gsf2wav gbarun gbs2wav sm83dis gsfcov
