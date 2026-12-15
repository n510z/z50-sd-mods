meta=json.loads((D.parent/'sd-menu-xd/out/EG1630XD.json').read_bytes())
img+=struct.pack('>H',binascii.crc_hqx(img,0))
assert binascii.crc_hqx(img,0)==0 and B+len(img)<0x11e20000
fw=D/'out/EG1630XF.BIN'
fw.write_bytes(img)
fw.with_suffix('.json').write_text(json.dumps(dict(sha256=sha(img),source=sha(src),symbols=meta['symbols'],edits=edits,crc16=0,camera_verified=False),indent=2))
print(sha(img),hex(cursor))
