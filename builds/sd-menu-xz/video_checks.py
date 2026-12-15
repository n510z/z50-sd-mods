import sys,subprocess,concurrent.futures as cf
def run(task):
 p=subprocess.run([sys.executable,'-B','test_video.py',task],capture_output=True,text=True)
 print(task,p.returncode,p.stdout[:65] if not p.returncode else p.stdout[-450:]+p.stderr[-500:],flush=True)
 return p.returncode
with cf.ThreadPoolExecutor(3) as pool:
 assert not sum(pool.map(run,sys.argv[1:]))
