"""Finite controls for FAR-CLOSURE-AUDIT; not a Lean proof."""
from itertools import product, combinations

def partitions(n):
    if n == 0:
        yield ()
        return
    for p in partitions(n-1):
        for b in range(max(p, default=-1)+2):
            yield p+(b,)

def labels(seq):
    seen = {}
    return tuple(seen.setdefault(s,len(seen)) for s in seq)

def refines(p,q):
    return all(p[i]!=p[j] or q[i]==q[j] for i,j in combinations(range(len(p)),2))

def persistent(p,actions):
    return all(p[i]!=p[j] or p[a[i]]==p[a[j]]
               for a in actions for i,j in combinations(range(len(p)),2))

def dynamic(obs,actions):
    p=labels(obs)
    rounds=0
    while True:
        q=labels((p[i], *(p[a[i]] for a in actions)) for i in range(len(p)))
        if p==q: return p,rounds
        p=q
        rounds+=1

def weight_profile(row, p):
    return tuple(sum(row[j] for j,k in enumerate(p) if k==b)
                 for b in range(max(p,default=-1)+1))

def lumpable(p, matrices):
    return all(p[i]!=p[j] or weight_profile(M[i],p)==weight_profile(M[j],p)
               for M in matrices for i,j in combinations(range(len(p)),2))

def stochastic(obs,matrices):
    p=labels(obs)
    while True:
        q=labels((p[i], *(weight_profile(M[i],p) for M in matrices)) for i in range(len(p)))
        if p==q:return p
        p=q

def run():
    family=det=stoch=0
    for n in range(5):
        ps=list(partitions(n))
        for k,l in product(ps,repeat=2):
            p=labels(zip(k,l))
            assert all((refines(x,k) and refines(x,l))==refines(x,p) for x in ps)
            least=[x for x in ps if refines(x,k) and refines(k,x) and refines(x,l) and refines(l,x)]
            assert bool(least)==(k==l)
            family+=1
        for obs in ps:
            for a in product(range(n),repeat=n):
                p,rounds=dynamic(obs,(a,))
                assert refines(p,obs) and persistent(p,(a,))
                assert all(refines(q,p) for q in ps if refines(q,obs) and persistent(q,(a,)))
                assert rounds<=n-len(set(obs))
                det+=1
        if n<=3:
            rows=[r for r in product(range(3),repeat=n) if sum(r)==2]
            for M in product(rows,repeat=n):
                for obs in ps:
                    p=stochastic(obs,(M,))
                    assert refines(p,obs) and lumpable(p,(M,))
                    assert all(refines(q,p) for q in ps if refines(q,obs) and lumpable(q,(M,)))
                    if n: stoch+=1
    for n in range(2,13):
        a=tuple(min(i+1,n-1) for i in range(n))
        obs=(0,)*(n-1)+(1,)
        p,t=dynamic(obs,(a,))
        assert len(set(p))==n and t==n-2
    # The explicit continuation test is absent, but the action descends.
    tests=((0,1),)
    a=(1,0)
    assert tuple(tests[0][i] for i in a) not in tests
    assert persistent(labels(tests[0]),(a,))
    # Exact reconstruction (kernel inclusion) does not extend to a greatest
    # adequate approximate partition, even on these three scalar values.
    y=(0,2,4)
    adequate=[p for p in partitions(3) if all(p[i]!=p[j] or abs(y[i]-y[j])<=2
                                            for i,j in combinations(range(3),2))]
    assert (0,0,1) in adequate and (0,1,1) in adequate
    assert not any(all(refines(q,p) for q in adequate) for p in adequate)
    print(f"{family} contract-family partition pairs; {det} exact deterministic models;"
          f" {stoch} finite stochastic models; 11 sharp-bound controls;"
          " continuation and approximate counterexamples PASS")

if __name__=='__main__': run()
