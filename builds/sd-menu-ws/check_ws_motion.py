"""Read-only timing, duplicate and hue checks for the four short WS clips."""
import av, json, os, hashlib
from pathlib import Path
from fractions import Fraction
import numpy as np
base=Path(__file__).resolve().parent
folder=Path(os.environ["TEMP"])/"Z50-WS-1215-pair"
report={}
for tag in ("infrared","off","green-off","green-infrared"):
    _,name,size=json.loads((base/"report"/f"ws-pair-{tag}.json").read_text())["clips"][0]
    path=folder/name
    assert path.stat().st_size==size
    pts=[]; hashes=[]; frames=[]; bad=[]
    with av.open(str(path)) as clip:
        video=clip.streams.video[0]
        video.thread_type="AUTO"
        for i,frame in enumerate(clip.decode(video)):
            pts.append(frame.pts*frame.time_base)
            if frame.is_corrupt: bad.append(i)
            hashes.append(hashlib.blake2s(frame.to_ndarray(format="yuv420p")).digest())
            frames.append(frame.reformat(width=320,height=180,format="rgb24").to_ndarray())
    a=np.array(frames,dtype=np.float32)
    mae=np.mean(abs(np.diff(a,axis=0)),axis=(1,2,3))
    info=dict(frames=len(a),intervals_seconds=sorted(set(str(y-x) for x,y in zip(pts,pts[1:]))),
              bad_timing=[i for i,(x,y) in enumerate(zip(pts,pts[1:]),1) if y-x!=Fraction(1,25)],
              corrupt=bad,duplicates=len(a)-len(set(hashes)),
              mae_percentiles_0_50_95_100=np.percentile(mae,[0,50,95,100]).round(3).tolist(),
              max_delta_at=int(mae.argmax()+1))
    if tag.startswith("green"):
        # Central part of bottle body, well away from its edges.
        roi=a[:,48:102,119:158,:].mean(axis=(1,2))
        rg=roi[:,0]-roi[:,1]
        info.update(roi_xyxy=[119,48,158,102],roi_mean_rgb=roi.mean(axis=0).round(2).tolist(),
                    roi_red_minus_green_range=[round(float(op(rg)),2) for op in (min,max)],
                    roi_max_rg_step=round(float(max(abs(np.diff(rg)))),2))
    report[name]=info
    print(name,info,flush=True)
(base/"report"/"physical-ws-motion.json").write_text(json.dumps(report,indent=2))

