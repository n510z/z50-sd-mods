import struct,json
from xm import D,XM,decode_log
root=D/'report'
read=lambda x:json.loads((root/x).read_bytes())
cases={k:v['events'] for k,v in read('ptp-paths.json')['cases'].items()}
for k in ['replay','ready']:cases[k]=read(k+'-qemu-saved.json')['ram']
result={}
for k,rows in cases.items():
 data=bytearray(2176)
 struct.pack_into('<4I',data,0,XM,len(rows),2,len(data))
 for i,r in enumerate(rows):struct.pack_into('<16I',data,128+i*64,*r)
 result[k]=decode_log(data)
 print(k,result[k]['summary'])
assert len({v['summary'] for v in result.values()})==7
(root/'decoded-tests.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
