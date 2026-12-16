"""Reproduce benchmark figures from processed CSV files."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', type=Path, default=ROOT/'data/benchmark/processed')
    p.add_argument('--out', type=Path, default=ROOT/'reports/figures')
    a = p.parse_args()
    s = pd.read_csv(a.input/'benchmark_summary.csv')
    c = pd.read_csv(a.input/'benchmark_comparisons.csv')
    a.out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42})
    def save(fig, name):
        fig.tight_layout()
        for ext in ('pdf','png'):
            fig.savefig(a.out/f'{name}.{ext}', dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('Saved', name)
    d = s[s.batch_size == 500]
    fig, ax = plt.subplots(figsize=(3.5,2.6))
    for method,label,marker,style in [('thread_pool','Thread pool','s','--'),('async_io','Async I/O','o','-')]:
        q=d[d.method==method].sort_values('workers')
        ax.plot(q.workers,q.median_rps,marker=marker,linestyle=style,label=label)
    ax.axhline(d[d.method=='sequential'].median_rps.iloc[0],color='gray',linestyle=':',label='Sequential')
    ax.set(xlabel='Concurrency',ylabel='Throughput (requests/s)',xticks=[4,8,16],ylim=(0,None)); ax.legend(frameon=False); ax.grid(axis='y',alpha=.2)
    save(fig,'benchmark_fig1_throughput')
    fig,ax=plt.subplots(figsize=(3.5,2.6))
    q=pd.concat([d[d.method=='sequential'],d[(d.method=='thread_pool')&(d.workers==16)],d[(d.method=='async_io')&(d.workers==16)]])
    x=np.arange(3)
    for i,(col,label) in enumerate([('median_latency_ms','Median'),('p95_ms','P95'),('p99_ms','P99')]):
        ax.bar(x+(i-1)*.24,q[col],.24,label=label)
    ax.set(xticks=x,xticklabels=['Sequential','Thread 16','Async 16'],ylabel='Request latency (ms)',ylim=(0,150));ax.legend(frameon=False,ncol=3,loc='upper center');ax.grid(axis='y',alpha=.2)
    save(fig,'benchmark_fig2_latency')
    fig,ax=plt.subplots(figsize=(3.5,2.6))
    q=c[c.baseline=='sequential'];x=np.arange(3)
    for i,n in enumerate([100,300,500]):
        r=q[q.batch_size==n].sort_values('workers');ax.bar(x+(i-1)*.24,r.median_paired_speedup,.24,label=f'N={n}')
    ax.set(xticks=x,xticklabels=['4','8','16'],xlabel='Async concurrency',ylabel='Paired speedup (×)',ylim=(0,19));ax.legend(frameon=False,ncol=3,loc='upper center');ax.grid(axis='y',alpha=.2)
    save(fig,'benchmark_fig3_speedup')
    fig,ax=plt.subplots(figsize=(3.5,3.2))
    q=c[c.baseline=='thread_pool'].sort_values(['batch_size','workers']);y=np.arange(len(q));v=q.median_paired_reduction_pct.to_numpy()
    ax.errorbar(v,y,xerr=[v-q.ci_low.to_numpy(),q.ci_high.to_numpy()-v],fmt='o',capsize=3,markersize=4)
    ax.axvline(0,color='gray',linestyle='--');ax.set(yticks=y,yticklabels=[f'N={n}, w={w}' for n,w in zip(q.batch_size,q.workers)],xlabel='Batch time reduction (%)');ax.invert_yaxis();ax.grid(axis='x',alpha=.2)
    save(fig,'benchmark_fig4_paired_ci')

if __name__=='__main__':
    main()
