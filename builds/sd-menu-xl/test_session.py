"""One persistent localhost session. Real XL ARM callbacks; simulated REC and previously obtained frames."""
import socket,threading,json,base64,struct,time,tempfile
import test_pixels as q
import monitor
q.load()
q.toggle(True)
root=q.D/'report'
states=[0,1,1,2,0,0,0]
seqs=[0,0,0,0,4,4,12]
log=[];state=-1;failed=[]
q.c.map(0xc24df000,4096)
for a in [0xc18c0650,0xc233f2e8]:q.c.map(a,4)
def handle(op,p):
 global state
 if op==0x1015:return bytes([100]),[0x2001,[]]
 if op==0x94fd:
  assert p[1]==10
  state+=1
  rec=states[state]
  q.c.word(0xc1816a40,rec)
  address=q.RAM+0x9000
  q.c.write(address,struct.pack('<IHHI5I',32,1,op,4,*p))
  assert q.c.call(q.c.read_word(0x11387ff0),(0,address,0,0))==0
  r=q.responses.pop()
  assert r[1]==rec
  return b'',[0x2001,r]
 assert op==0x94ff and states[state]==0 and p[:2]==[0xfeeb,q.MAGIC]
 seq=seqs[state]
 q.c.word(q.DBG+4,seq)
 if seq:
  q.c.write(q.DBG+128,(root/f'qemu-play-{seq}.pkt').read_bytes())
  q.c.word(q.DBG+8,0x4b584746)
 data=q.request(p[2])
 return data,[0x2001,[0x2001,len(data),*struct.unpack_from('<II',data,4),q.MAGIC]]
srv=socket.socket()
srv.bind(('127.0.0.1',0));srv.listen(1)
def endpoint():
 try:
  with srv.accept()[0] as conn,conn.makefile('rwb') as f:
   for line in f:
    op,p=json.loads(line)
    data,resp=handle(op,p)
    log.append(dict(op=hex(op),stage=state,bytes=len(data),response=resp))
    f.write(json.dumps([base64.b64encode(data).decode(),resp]).encode()+b'\n');f.flush()
 except Exception as e:failed.append(str(e));raise
thread=threading.Thread(target=endpoint,daemon=True);thread.start()
class Client:
 def device_info(self):return dict(model='Z 50',version='V2.60')
 def read(self,op,p):
  f.write(json.dumps([op,p]).encode()+b'\n');f.flush()
  data,resp=json.loads(f.readline());return base64.b64decode(data),resp
 def send(self,op,p):return self.read(op,p)[1]
with socket.create_connection(srv.getsockname(),timeout=20) as s,s.makefile('rwb') as f,tempfile.TemporaryDirectory() as td:
 out=q.Path(td)
 count=monitor.monitor(Client(),out,20,lambda im:state<6)
 assert count==2 and state==6
 for seq in [4,12]:
  assert (out/f'play-{seq:08}.pkt').read_bytes()==(root/f'qemu-play-{seq}.pkt').read_bytes()
thread.join(timeout=3);srv.close()
q.toggle(False)
assert not failed and not thread.is_alive()
assert all(x['stage'] not in (1,2,3) for x in log if x['bytes']>1)
(root/'session.json').write_text(json.dumps(dict(sha256=q.report['sha256'],passed=True,connections=1,physical=False,transport='localhost TCP with XL Unicorn ARM PTP handlers and two QEMU snapshots. Synthetic battery and recording states.',states=states,new_frames=count,log=log),indent=2))
print('One connection,',len(log),'requests,',count,'unique playback frames')
