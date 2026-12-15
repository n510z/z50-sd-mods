"""Prepare a short RGB48 job, or encode a finished one. No audio or camera I/O."""
from pathlib import Path
from fractions import Fraction
import argparse
import struct
import os
import tempfile
import av
import numpy as np

def unpack_video(source, dest, count):
    if dest.exists() or count<1:
        raise ValueError('use a new path and positive frame count')
    with av.open(str(source)) as f, tempfile.TemporaryFile(dir=dest.parent) as work:
        v=f.streams.video[0]
        frames=0
        for frame in f.decode(v):
            if frames==0:
                w,h=frame.width,frame.height
                if not (1<=w<=4096 and 1<=h<=4096): raise ValueError('unsupported geometry')
                work.write(bytes(16))
            if (frame.width,frame.height)!=(w,h): raise ValueError('dimensions changed')
            if work.tell()+w*h*6>=2**31: raise ValueError('2 GiB limit, reduce --frames')
            work.write(frame.to_ndarray(format='rgb48le').astype('<u2',copy=False).tobytes())
            frames+=1
            if frames==count: break
        if not frames: raise ValueError('empty input')
        work.seek(0)
        work.write(struct.pack('<4sIII',b'ZR16',w,h,frames))
        work.seek(0)
        with dest.open('xb') as out:
            while block:=work.read(1<<20): out.write(block)
        print(f'{frames} frames, {w}x{h}, source average rate {v.average_rate}')

def encode_video(src, dest, fps):
    if dest.exists() or fps<=0: raise ValueError('use a new file and positive fps')
    with src.open('rb') as data:
        magic,w,h,n=struct.unpack('<4sIII',data.read(16))
        if (magic!=b'ZR16' or w%2 or h%2 or not 0<w<=4096 or not 0<h<=4096 or not n
                or os.fstat(data.fileno()).st_size!=16+w*h*n*6):
            raise ValueError('incomplete R16 or unsupported H.264 dimensions')
        with av.open(str(dest),'w') as out:
            video=out.add_stream('libx264',rate=fps)
            video.width=w
            video.height=h
            video.pix_fmt='yuv420p'
            video.options={'crf':'14'}
            for _ in range(n):
                rgb=np.frombuffer(data.read(w*h*6),'<u2').reshape(h,w,3)
                frame=av.VideoFrame.from_ndarray(rgb,format='rgb48le')
                for packet in video.encode(frame): out.mux(packet)
            for packet in video.encode(): out.mux(packet)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(required=True,dest='cmd')
    to=sub.add_parser('input')
    to.add_argument('clip',type=Path)
    to.add_argument('r16',type=Path)
    to.add_argument('--frames',type=int,default=8)
    back=sub.add_parser('output')
    back.add_argument('r16',type=Path)
    back.add_argument('clip',type=Path)
    back.add_argument('--fps',type=Fraction,required=True)
    a=p.parse_args()
    if a.cmd=='input': unpack_video(a.clip,a.r16,a.frames)
    else: encode_video(a.r16,a.clip,a.fps)
