"""Synthetic robustness benchmark; does not use or reconstruct any CAAS recording."""
import argparse
import json
from collections import Counter, defaultdict
import numpy as np
import caas_music_structure_probe as p

SEEDS=(101, 202, 303, 404, 505, 606)
PALETTE=np.array([60,62,64,65,67,69,71,72,74,76,77,79])


def melody(seed):
    rng=np.random.default_rng(seed)
    # Non-repeating adjacent pitches, varied intervals, 24 note sequence.
    notes=[]
    for _ in range(24):
        n=int(rng.choice(PALETTE[PALETTE != notes[-1]]) if notes else rng.choice(PALETTE))
        notes.append(n)
    return np.array(notes)


def render(notes, *, seconds=.25, transpose=0, timbre='sine', backing=0., gain=1., seed=0, lead_in=0.):
    rate=p.RATE
    frames=int(round(seconds*rate))
    t=np.arange(frames)/rate
    fade=np.minimum(1,np.minimum(t/.012,(seconds-t)/.018)).clip(0,1)
    out=[]
    for i, note in enumerate(notes):
        f=440*2**((int(note)+transpose-69)/12)
        if timbre=='sine':
            lead=np.sin(2*np.pi*f*t)
        elif timbre=='bright':
            lead=sum(a*np.sin(2*np.pi*h*f*t+0.2*h) for h,a in enumerate((1,.50,.30,.15),1))
            lead/=1.95
        elif timbre=='reed':
            lead=sum(a*np.sin(2*np.pi*h*f*t+.4*h) for h,a in ((1,1),(3,.6),(5,.25),(7,.15)))/2
        else:
            raise ValueError(timbre)
        # Shared regular chord bed independent of melody. Four chord blocks.
        root=[48,53,55,48][(i//6)%4]+transpose
        chord=sum(np.sin(2*np.pi*440*2**((root+k-69)/12)*t) for k in (0,4,7))/3
        wave=.40*gain*(lead*(1-backing)+chord*backing)*fade
        out.append(wave)
    return np.r_[np.zeros(int(rate*lead_in)), np.concatenate(out)]


def run(seeds=SEEDS, stress=False):
    rows=[]
    for seed in seeds:
        notes=melody(seed)
        reordered=np.random.default_rng(seed+100).permutation(notes)
        independent=melody(seed+7777)
        specs=[
            ('same_transposed',True,notes,{}, {'transpose':5}),
            ('same_tempo_slow',True,notes,{}, {'seconds':.3125}),
            ('same_tempo_fast',True,notes,{}, {'seconds':.2}),
            ('same_timbre_shift',True,notes,{}, {'timbre':'bright','transpose':-3,'gain':.5}),
            ('same_combined',True,notes,{'timbre':'bright','backing':.30},{'seconds':.3125,'timbre':'reed','backing':.30,'transpose':5,'gain':.5,'lead_in':.25}),
            ('same_backing_change',True,notes,{}, {'backing':.50,'timbre':'bright'}),
            ('reordered_same_notes',False,reordered,{},{}),
            ('independent_same_scale',False,independent,{},{}),
            ('independent_shared_backing',False,independent,{'timbre':'bright','backing':.65},{'timbre':'bright','backing':.65}),
            ('reordered_shared_backing',False,reordered,{'backing':.65},{'backing':.65}),
        ]
        if stress:
            specs=[
                ('same_dominant_backing',True,notes,{'backing':.85},{'backing':.85,'timbre':'reed','transpose':5}),
                ('different_dominant_shared_backing',False,independent,{'backing':.85},{'backing':.85}),
                ('same_melody_dominant_new_backing',True,notes,{}, {'backing':.85}),
            ]
        for name,related,other,aa,bb in specs:
            a,_=p.extract(render(notes,seed=seed,**aa))
            b,_=p.extract(render(other,seed=seed+1,**bb))
            result=p.compare(a,b)
            pred=result['status']=='ORDERED_CHROMA_SIMILARITY_CANDIDATE'
            rows.append({'seed':seed,'scenario':name,'same_lead_sequence_by_construction':related,'candidate':pred,'status':result['status'],'best_score':None if result['best'] is None else result['best']['score'],'shuffle_margin':result.get('score_minus_shuffled_q95'),'support_bins':None if result['best'] is None else result['best']['bins_at_or_above_support_threshold']})
    by=defaultdict(list)
    for row in rows: by[row['scenario']].append(row)
    summaries=[]
    for name, group in by.items():
        scores=[x['best_score'] for x in group if x['best_score'] is not None]
        summaries.append({'scenario':name,'same_lead_sequence_by_construction':group[0]['same_lead_sequence_by_construction'],'count':len(group),'candidates':sum(x['candidate'] for x in group),'min_score':min(scores) if scores else None,'max_score':max(scores) if scores else None})
    counts=Counter(('TP' if x['candidate'] else 'FN') if x['same_lead_sequence_by_construction'] else ('FP' if x['candidate'] else 'TN') for x in rows)
    return {'schema':'synthetic-music-structure-benchmark/1','scope':'SYNTHETIC_ONLY_NOT_CAAS','seeds':list(seeds),'counts':dict(counts),'summaries':summaries,'rows':rows,'limitations':'Small deterministic synthetic stress test, not a population accuracy estimate. Lead sequence equality by construction, no audio of the studio used. Thresholds untouched from v0.1. Shared backing is a deliberately difficult negative for lead-motif inference.'}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',choices=['v01','v02'],default='v02')
    parser.add_argument('--split',choices=['development','holdout','stress'],default='development')
    args=parser.parse_args()
    if args.model=='v01':
        import caas_music_structure_probe_v01 as p
    seeds=SEEDS if args.split=='development' else (1701,1933,2207,2519,2903,3191,3469,3803)
    result=run(seeds,args.split=='stress')
    result.update(model=args.model,split=args.split)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
