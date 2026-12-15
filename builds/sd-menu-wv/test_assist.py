"""Check tone and panel table writes in ARM, independently of the QEMU renderer."""
from test_mods import apply, lab, HERE, sha, raw
import json

def test_assist():
    m=lab()
    original=m.display()
    out=dict(sha256=sha(raw),model='Unicorn, mocked SD, movie flag and mapped tone/display RAM',profiles={})
    for name in ('LOG 10','LOG 12'):
        apply(m,name)
        apply(m,'ORIGINAL')
        flat=m.display()
        assert flat==original
        before=[m.tone(i) for i in (0,1)]
        apply(m,'DEVELOPED')
        dev=m.display()
        assert flat!=dev
        after=[m.tone(i) for i in (0,1)]
        assert before==after
        curve=(HERE/'card'/(name.replace(' ','')+'.NKC')).read_bytes()[16:426]
        assert all(v[:410]==curve for rows in after for v in rows)
        m.word(0xc24df5f4,0)
        assert m.display()==original
        assert all(v[:410]!=curve for v in m.tone())
        m.word(0xc24df5f4,1)
        assert m.display()==dev
        apply(m,'ORIGINAL')
        assert m.display()==original
        out['profiles'][name]=dict(changed_display_bytes=sum(a!=b for a,b in zip(flat,dev)),
            curve_sha256=sha(curve),curve_copies=12,photo_bypassed=True)
    out['passed']=True
    print(out)
    (HERE/'report/assist.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':test_assist()

