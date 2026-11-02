"""
Formulas, traces and the satisfaction relation of Chapter 5, written independently
of any ASP. Items of a part are (atom, sign) or 'bot'. An empty part is top.
"""
import random
from dataclasses import dataclass
WEAK='w'
@dataclass(frozen=True)
class Conj:
    prev: tuple=(); cur: tuple=(); nxt: tuple=()
    def parts(self): return (self.prev,self.cur,self.nxt)
@dataclass(frozen=True)
class F:
    kind: str; ant: tuple; cq: tuple     # ini: ant=() and cq has current parts only
def lit_val(st,it):
    if it=='bot': return False
    a,s=it; return (a in st)==s
def part_sat(states,t,part):
    if t==WEAK: return 'bot' not in part
    return all(lit_val(states[t],i) for i in part)
class Fin:
    """finite trace; positions 0..n-1, successor of n-1 is the weak point"""
    def __init__(s,states): s.st=list(states); s.n=len(states)
    def succ(s,t): return WEAK if t==s.n-1 else t+1
    def conj(s,t,c):
        return ((not c.prev) or (t>0 and part_sat(s.st,t-1,c.prev))) and part_sat(s.st,t,c.cur) and part_sat(s.st,s.succ(t),c.nxt)
    def weak(s,c): return all('bot' not in p for p in c.parts())
    def dnf(s,t,d): return any(s.conj(t,c) for c in d)
    def ev(s,t,d):
        return any(any(s.conj(u,c) for u in range(t,s.n)) or s.weak(c) for c in d)
    def conj_s(s,t,c):
        # the strong reading of an antecedent: a next part needs an observed successor
        return ((not c.prev) or (t>0 and part_sat(s.st,t-1,c.prev))) and part_sat(s.st,t,c.cur) and \
          ((not c.nxt) or (t<s.n-1 and part_sat(s.st,t+1,c.nxt)))
    def holds(s,f,t):
        if f.kind=='ini': return t!=0 or s.dnf(0,f.cq)
        a=any(s.conj_s(t,c) for c in f.ant)
        return (not a) or (s.ev(t,f.cq) if f.kind=='res' else s.dnf(t,f.cq))
    def points(s): return list(range(s.n))
class Lasso:
    """u.(v)^omega, evaluated on the unrolled word. holds(f,p) quantifies over all occurrences of point p."""
    def __init__(s,u,v):
        s.u=list(u); s.v=list(v); s.i=len(u); s.j=len(u)+len(v)
        s.st=s.u+s.v
    def word(s,k):
        return s.st[k] if k<s.j else s.v[(k-s.i)%len(s.v)]
    def bound(s): return s.j+2*len(s.v)+2
    def conj(s,k,c):
        return ((not c.prev) or (k>0 and all(lit_val(s.word(k-1),i) for i in c.prev))) and \
          all(lit_val(s.word(k),i) for i in c.cur) and all(lit_val(s.word(k+1),i) for i in c.nxt)
    def dnf(s,k,d): return any(s.conj(k,c) for c in d)
    def ev(s,k,d): return any(s.conj(u,c) for c in d for u in range(k,k+s.j+2*len(s.v)+3))
    def hk(s,f,k):
        if f.kind=='ini': return k!=0 or s.dnf(0,f.cq)
        a=s.dnf(k,f.ant)
        return (not a) or (s.ev(k,f.cq) if f.kind=='res' else s.dnf(k,f.cq))
    def occurrences(s,p):
        if p<s.i: return [p]
        return [p+m*len(s.v) for m in range(3)]
    def holds(s,f,p): return all(s.hk(f,k) for k in s.occurrences(p))
    def points(s): return list(range(s.j))
    def satisfies(s,f): return all(s.hk(f,k) for k in range(s.bound()))
def normal_form(u,v):
    """Rotation of the thesis normal form: (u.v1)(v2..vk v1)^omega"""
    return list(u)+[v[0]], list(v[1:])+[v[0]]
ATOMS=('a','b','c')
def rnd_part(r,maxn=2,bot=0.05):
    n=r.choice([0,0,1,1,2])
    n=min(n,maxn)
    p=[(r.choice(ATOMS),r.random()<.5) for _ in range(n)]
    if r.random()<bot: p.append('bot')
    return tuple(p)
def rnd_conj(r,**k): return Conj(rnd_part(r,**k),rnd_part(r,**k),rnd_part(r,**k))
def rnd_cur(r,**k): return Conj((),rnd_part(r,**k) or (('a',True),),())
def rnd_dnf(r,cur=False,**k):
    return tuple((rnd_cur(r,**k) if cur else rnd_conj(r,**k)) for _ in range(r.choice([1,1,2])))
def rnd_formula(r,kinds=('inv','res','ini'),**k):
    kd=r.choice(kinds)
    if kd=='ini': return F('ini',(),rnd_dnf(r,cur=True,**k))
    return F(kd,rnd_dnf(r,**k),rnd_dnf(r,**k))
def rnd_state(r): return frozenset(a for a in ATOMS if r.random()<.5)
