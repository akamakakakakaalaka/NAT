"""Paths shared by the GHX -> GAX tools (renderers from tools/, measured tables in data/)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', 'tools'))
GBS2WAV = os.path.join(TOOLS, 'gbs2wav')      # build with `make -C tools gbs2wav`
GSF2WAV = os.path.join(TOOLS, 'gsf2wav')
BFBB_LIB = 'AGB-BSQE-USA.gsflib'               # JoshW's Battle for Bikini Bottom GSF set (the host)
