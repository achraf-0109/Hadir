"""Microbenchmark de la comparaison seule (sans chargement ni FaceNet)."""
import time
import numpy as np
from scripts.recognize import identify


def benchmark(t,ids,C,threshold,repeats,out):
    for e in t: identify(e,ids,C,threshold)
    rows=[]
    for _ in range(repeats):
        for e in t:
            start=time.perf_counter_ns(); identify(e,ids,C,threshold); rows.append((time.perf_counter_ns()-start)/1e6)
    a=np.array(rows)
    np.savetxt(out/'comparison_latency_ms.csv',a,header='latency_ms',comments='')
    return {'scope':'identify only; no detector, embedding extraction, camera or liveness','samples':len(a),'repeats':repeats,'mean_ms':float(a.mean()),'median_ms':float(np.median(a)),'p95_ms':float(np.percentile(a,95)),'p99_ms':float(np.percentile(a,99)),'min_ms':float(a.min()),'max_ms':float(a.max()),'std_ms':float(a.std())}
