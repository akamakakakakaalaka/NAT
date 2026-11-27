import zlib,struct,re,sys
def load(path):
    b=open(path,'rb').read(); rl,pl,crc=struct.unpack('<III',b[4:16])
    u=zlib.decompress(b[16+rl:16+rl+pl]) if pl else b''
    t=b[16+rl+pl:]
    tags=dict(re.findall(r'^\s*([^=\n]+?)\s*=(.*)$',t[5:].decode('utf-8','replace'),re.M)) if t[:5]==b'[TAG]' else {}
    if u:
        ep,off,sz=struct.unpack('<III',u[:12]); return ep,off,u[12:12+sz],tags
    return None,None,b'',tags
