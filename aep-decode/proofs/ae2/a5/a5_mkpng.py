import zlib, struct, sys
def ch(t,d): c=struct.pack(">I",len(d))+t+d; return c+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
w=h=16
raw=b"".join(b"\x00"+bytes([200,50,50,255])*w for _ in range(h))
xmp=b'<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:description>A5MARKERXMP</dc:description></rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>'
itxt=b"XML:com.adobe.xmp\x00\x00\x00\x00\x00"+xmp
open(sys.argv[1],"wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+ch(b"iTXt",itxt)+ch(b"IDAT",zlib.compress(raw))+ch(b"IEND",b""))
