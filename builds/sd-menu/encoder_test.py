"""Carry actual menu state into recording_lab's independent Unicorn instance."""
import json
from test_menu import Lab, HERE, raw, sha, state
from recording_lab import RecordingLab, MODES

def run():
    bench=RecordingLab(raw)
    m=Lab()
    assert m.parse()==16
    data=dict(sha256=sha(raw),fixture='Copy of state created by sd_apply into recording_lab. Synthetic card capacity, recorder settings, no video frames.',cases=[])
    for i,want in enumerate([(144,120),(120,100),(72,60),None]):
        assert m.choose(4+i)==0
        ptr=m.word(state+4)
        if not i: bench.c.map(ptr,4096)
        bench.c.write(state,bytes(m.u.mem_read(state,8)))
        bench.c.write(ptr,bytes(m.u.mem_read(ptr,16)))
        for mode in MODES:
            for quality in [0,1]:
                case=bench.run(mode,quality)
                case['override']=want
                data['cases'].append(case)
    (HERE/'report/encoder.json').write_text(json.dumps(data,indent=2)+'\n')
    reference={(c['mode'],c['requested_quality']):c for c in data['cases'] if not c['override']}
    for c in data['cases']:
        assert c['verdict']=='unknown_after_start_gate',c
        baseline=reference[c['mode'],c['requested_quality']]
        expected=list(c['override']) if c['mode'].startswith('4k') and c['override'] else baseline['encoder_max_average_mbps']
        assert c['encoder_max_average_mbps']==expected,(c['mode'],expected,c['encoder_max_average_mbps'])
        assert c['bitrate_max_average_mbps']==expected
        assert c['effective_property']==baseline['effective_property']
    print('encoder rows and start predicate',len(data['cases']))

if __name__=='__main__':
    run()
