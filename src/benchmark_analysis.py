import json
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.stats import binomtest

def analyze(path, out):
    rows=[json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines()]
    df=pd.DataFrame(rows)
    configs={('sequential',1),*((m,w) for m in ('thread_pool','async_io') for w in (4,8,16))}
    assert len(df)==273 and df.run_id.nunique()==273
    assert set(df.batch_size)=={100,300,500}
    assert set(df.phase)=={'eval','warmup'}
    for (n,phase),g in df.groupby(['batch_size','phase']):
        assert set(g.repeat)==set(range(10 if phase=='eval' else 3))
    for (n,phase,rep),g in df.groupby(['batch_size','phase','repeat']):
        assert len(g)==7 and set(zip(g.method,g.workers))==configs
        expected=None
        for r in g.itertuples():
            assert len(r.results)==r.requests==n
            assert r.error_count==sum(x['error'] for x in r.results)
            assert r.elapsed_seconds>0 and np.isclose(r.throughput_rps,n/r.elapsed_seconds)
            assert all(np.isfinite(x['latency_ms']) and x['latency_ms']>=0 for x in r.results)
            actual={x['request_id']:(x['status'],x['error']) for x in r.results}
            assert len(actual)==n
            if expected is None: expected=actual
            assert actual==expected
    e=df[df.phase=='eval']; summary=[]; comparisons=[]
    rng=np.random.default_rng(42)
    for (n,m,w),g in e.groupby(['batch_size','method','workers']):
        lat=[x['latency_ms'] for rr in g.results for x in rr]; errors=int(g.error_count.sum()); total=len(lat)
        p=errors/total; z=1.95996398454; den=1+z*z/total; center=(p+z*z/(2*total))/den; half=z*np.sqrt(p*(1-p)/total+z*z/(4*total**2))/den
        summary.append(dict(batch_size=n,method=m,workers=w,runs=len(g),requests=total,median_batch_s=g.elapsed_seconds.median(),median_rps=g.throughput_rps.median(),median_latency_ms=np.median(lat),p95_ms=np.percentile(lat,95),p99_ms=np.percentile(lat,99),errors=errors,error_rate=p,wilson_low=center-half,wilson_high=center+half))
    for n,g in e.groupby('batch_size'):
        for w in (4,8,16):
            a=g[(g.method=='async_io')&(g.workers==w)].set_index('repeat').elapsed_seconds.sort_index().to_numpy()
            for baseline,bw in [('sequential',1),('thread_pool',w)]:
                b=g[(g.method==baseline)&(g.workers==bw)].set_index('repeat').elapsed_seconds.sort_index().to_numpy()
                d=100*(1-a/b); ix=rng.integers(0,len(d),(10000,len(d))); ci=np.percentile(np.median(d[ix],axis=1),[2.5,97.5]); nonzero=d[d!=0]
                comparisons.append(dict(batch_size=n,workers=w,baseline=baseline,median_paired_reduction_pct=np.median(d),ci_low=ci[0],ci_high=ci[1],median_paired_speedup=np.median(b/a),sign_test_p=binomtest(int((nonzero>0).sum()),len(nonzero)).pvalue if len(nonzero) else 1.0))
    s=pd.DataFrame(summary); c=pd.DataFrame(comparisons)
    c["bonferroni_p"] = (c["sign_test_p"] * len(c)).clip(upper=1); c["significant_adjusted"] = c["bonferroni_p"] < 0.05
    out=Path(out);out.mkdir(parents=True,exist_ok=True);s.to_csv(out/'benchmark_summary.csv',index=False);c.to_csv(out/'benchmark_comparisons.csv',index=False)
    print('PASS:',len(df),'runs;',df.requests.sum(),'requests;',len(e),'eval runs;',e.requests.sum(),'eval requests')
    print('Batch time sum minutes:',df.elapsed_seconds.sum()/60)
    print(s.round(3).to_string(index=False));print(c.round(4).to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',default='data/benchmark/raw/benchmark_full.jsonl');p.add_argument('--out',default='data/benchmark/processed');a=p.parse_args();analyze(a.input,a.out)
