"""Check actual FAT MOV against a float64 evaluation of the original Adobe cube."""
from pathlib import Path
import sys, re, json, shutil, zlib
import numpy as np
import av
from build import EG, HERE, OUT, LUT, CARD, sha
from reference import reference
OUT=HERE.parent/'sd-menu-rec/out'

def playback(movie,dest):
    # Remux only. Preserve the compressed payload and PCM samples.
    with av.open(str(movie)) as src, av.open(str(dest),'w',format='mov') as dst:
        tracks={s.index:dst.add_stream_from_template(s) for s in src.streams}
        index=0
        for pkt in src.demux():
            if pkt.dts is None: continue
            if pkt.stream.type=='video':
                pkt.pts=pkt.dts=1001*index
                index+=1
            pkt.stream=tracks[pkt.stream.index]
            dst.mux(pkt)
    def payload(path):
        with av.open(str(path)) as src:
            return [sha(b''.join(bytes(p) for p in src.demux(video=0)))]
    assert payload(movie)==payload(dest)
    def pcm(path):
        with av.open(str(path)) as src:
            return sha(b''.join(f.to_ndarray().tobytes() for f in src.decode(audio=0)))
    assert pcm(movie)==pcm(dest)
    with av.open(str(dest)) as src:
        assert [f.pts for f in src.decode(video=0)]==[1001*i for i in range(index)]
    return sha(dest.read_bytes())

def check(folder,stem='ARCTIC',expected_eg=None):
    trace=json.loads((folder/'trace.json').read_text())
    log=(folder/'devices.log').read_text()
    use_lcd='Z50_REC_LCD_DMA slot=' in log
    exe='qemu-z50-rec-lcd.exe' if use_lcd else 'qemu-z50-rec.exe'
    base=OUT
    monitor=HERE/'out/monitor'
    if use_lcd and (monitor/exe).exists() and sha((monitor/exe).read_bytes())==trace['provenance']['qemu']['sha256']:
        base=monitor
    build=json.loads((base/('lcd-build.json' if use_lcd else 'rec-build.json')).read_text())
    expected_eg=expected_eg or sha(EG.read_bytes())
    assert trace['provenance']['firmware']['sha256']==expected_eg
    assert trace['provenance']['qemu']['sha256']==sha((base/exe).read_bytes())
    assert build[exe]==sha((base/exe).read_bytes())
    is_log=stem in ('LOG10','LOG12')
    if is_log:
        from log_reference import log_reference
        src_cube,blob=log_reference(stem,trace['lut'])
        assert trace['lut']['assist'] and use_lcd and base==monitor
    else:
        src_cube=(LUT if stem in ('ARCTIC','SUNSET') else HERE/'looks')/(stem+'.cube')
        blob=(CARD/(stem+'.Z3D')).read_bytes()
    crc='%08x'%zlib.crc32(blob[:-4])
    assert 'Z50_REC_INVALID' not in log and 'Z50_REC_SELECT source=ram n=33 crc='+crc in log
    calls=re.findall(r'Z50_REC_GRADE frame=(\d+) w=(\d+) h=(\d+) stride=(\d+) crc=(\w+)',log)
    assert calls and all(row[-1]==crc for row in calls)
    _,w,h,stride=map(int,calls[0][:4])
    movie,=list(folder.glob('*.mov'))
    with av.open(str(movie)) as src:
        stream=src.streams.video[0]
        assert stream.codec_context.name=='h264'
        pts=[]
        for f in src.decode(video=0):
            if not pts:
                assert f.format.name=='yuv420p'
                planes=[np.frombuffer(bytes(p),np.uint8).reshape(p.height,p.line_size)[:,:p.width] for p in f.planes]
                first=f.to_image()
            pts.append(f.pts)
    # Nikon's MOV muxer assigns CTTS triples for a B-frame encoder.
    # The local x264 model sends P frames in input order. Check complete
    # coverage of the timeline and report the original decode order.
    assert len(pts)>1 and sorted(pts)==[1001*i for i in range(len(pts))]
    assert len(pts)==len(calls)
    fat,=trace['fat']['movies']
    assert fat['sha256']==sha(movie.read_bytes()) and fat['size']==movie.stat().st_size
    assert [int(row[0]) for row in calls]==list(range(len(pts)))
    assert (w,h)==first.size and all(tuple(map(int,row[1:4]))==(w,h,stride) for row in calls)
    raw=np.fromfile(folder/'first.nv12',np.uint8).reshape(h*3//2,stride)
    y=raw[:h,:w]
    uv=raw[h:,:w]
    # Compare a subgrid of complete 2x2 chroma blocks away from the edges.
    yy,xx=np.mgrid[4:first.height-4:10,4:first.width-4:10]
    j=yy[...,None]+[0,0,1,1]
    i=xx[...,None]+[0,1,0,1]
    l=y[j,i].astype(float)
    cb,cr=[uv[yy//2,xx+k,None].astype(float) for k in [0,1]]
    t=(l-16)/219
    u=(cb-128)/224
    v=(cr-128)/224
    rgb=np.stack([t+1.5748*v,t-.187324*u-.468124*v,t+1.8556*u],axis=-1)
    values=np.rint(rgb.clip(0,1)*65535).astype(np.uint16)
    r,g,b=np.moveaxis(reference(src_cube,values)/65535.,-1,0)
    lum=.2126*r+.7152*g+.0722*b
    def block(a,b,c):return np.concatenate([a,b,c],axis=-1)
    expected=block(16+219*lum,128+224*((b-lum)/1.8556).mean(axis=-1,keepdims=True),
                   128+224*((r-lum)/1.5748).mean(axis=-1,keepdims=True))
    observed=block(planes[0][j,i],*[p[yy//2,xx//2,None] for p in planes[1:]])
    original=block(l,cb,cr)
    mae=lambda ref:float(np.abs(observed-ref).mean())
    stats=dict(sha256=expected_eg,emulator=build[exe],movie=sha(movie.read_bytes()),
               size=first.size,frames=len(pts),encoder_calls=len(calls),crc=crc,lut=stem,source='guest RAM',
               input_sha256=sha(raw.tobytes()),blocks=yy.size,mae_reference=mae(expected),mae_original=mae(original),
               method=trace['lut'],path=fat['path'],decode_pts=pts,monotonic=pts==sorted(pts))
    route=[e['key_request'] for e in trace['events'] if 'key_request' in e]
    assert [k['key'] for k in route]==['rec','rec']
    if 'events' in trace['lut']:
        events=trace['lut']['events']
        sy=json.loads(EG.with_suffix('.json').read_text())['symbols']
        route=[e for e in events if isinstance(e,dict)]+route
        retries=len(route)-7
        assert 0<=retries<=4
        assert [k['key'] for k in route]==['i']+['ok']*(1+retries)+['right','ok','i','rec','rec']
        for key in ('sd_tile_ok','sd_menu','sd_live_keys'):
            assert hex(sy[key]&~1) in events
        assert '0x11e179dc' in events
        last=trace['events'][-1]
        assert last['ready']==3 and not any(last[k] for k in ('error_mask','lock','prep','rec_state'))
    assert all(ev['transport']=='EXMCU' and ev['queued_pair']==i for i,ev in enumerate(route))
    stats['buttons']=[ev['key'] for ev in route]
    if use_lcd and 'events' in trace['lut']:
        from PIL import Image
        shots=folder
        imgs=[np.asarray(Image.open(shots/('lcd-'+tag+'.png')).convert('RGB'))[42:438].astype(int)
              for tag in ('first','second')]
        # Stable part of the eight nominal synthetic colour bars. A moving
        # marker covers less than half a bar. The medians exclude that marker.
        bars=np.array([[212 if (7-i)&b else 1 for b in [2,4,1]] for i in range(8)])
        stats['preview_rgb_mae']={}
        for img,profile in zip(imgs,['SUNSET','ARCTIC']):
            obs=np.median(img[76:143].reshape(-1,8,90,3),axis=(0,2))
            pred=reference(LUT/(profile+'.cube'),bars*257)/257.
            err=float(np.abs(obs-pred).mean())
            assert err<5, (profile,err)
            stats['preview_rgb_mae'][profile]=err
        # Colour bars must be visible in both screenshots, not a uniformly tinted blank.
        assert min(image.std(axis=(0,1)).min() for image in imgs)>30
        stats['preview_pixels_changed']=int(np.count_nonzero(np.max(abs(imgs[1]-imgs[0]),axis=2)>3))
        assert stats['preview_pixels_changed']>imgs[0].shape[0]*720*.2
    if is_log:
        from log_reference import verify_lcd
        stats['display']=verify_lcd(folder,src_cube)
        curve=(CARD/(stem+'.NKC')).read_bytes()[16:426]
        flags=re.findall(r'Z50_MOD_LOG_DISPLAY assist=(\d+) curve=(\w+)',log)
        assert flags[:2]==[(k,'%08x'%zlib.crc32(curve)) for k in ('0','1')],flags
        assert not any(k!='1' for k,_ in flags[1:])
        stats['display']['assist_events']=flags
        last=trace['events'][-1]
        assert last['ready']==3 and all(not last[k] for k in ('error_mask','lock','prep','rec_state'))
        stats['display']['returned_to_live']=True
    print({k:v for k,v in stats.items() if k not in ('decode_pts','method')})
    assert mae(expected)<4 and mae(expected)<.5*mae(original)
    out=HERE/'report'
    if 'events' in trace['lut']:
        out=out/('lcd' if use_lcd else 'keys')
        out.mkdir(exist_ok=True)
    elif stem!='ARCTIC':
        out=out/stem
        out.mkdir(exist_ok=True)
    first.save(out/'recorded.png')
    shutil.copyfile(movie,out/(stem+'.mov'))
    stats['playback']=playback(movie,out/(stem+'-view.mov'))
    archive=out/'capture'
    archive.mkdir(exist_ok=True)
    for name in ('trace.json','devices.log','first.nv12','fat-001.mov'):
        if folder.resolve()!=archive.resolve():
            shutil.copyfile(folder/name,archive/name)
    if is_log and folder.resolve()!=archive.resolve():
        for shot in folder.glob('mon-*.png'):
            shutil.copyfile(shot,archive/shot.name)
    if use_lcd and 'events' in trace['lut'] and shots.resolve()!=archive.resolve():
        for tag in ('lv','tile','first','second','saved','returned'):
            name='lcd-'+tag+'.png'
            shutil.copyfile(shots/name,archive/name)
    (out/'movie.json').write_text(json.dumps(stats,indent=2))
    (out/'record.log').write_text('\n'.join(x for x in log.splitlines() if x.startswith(('Z50_REC_','Z50_EXMCU_KEY'))))
if __name__=='__main__':check(Path(sys.argv[1]),*sys.argv[2:])
