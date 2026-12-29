import sys,json
from fpylll import IntegerMatrix, LLL, BKZ
from fpylll.algorithms.bkz2 import BKZReduction
d=json.load(sys.stdin)
M=IntegerMatrix.from_matrix(d['M'])
LLL.reduction(M)
b=d.get('bkz')
if b:
    bs=b if isinstance(b,list) else [b]
    tgt=d.get('target')
    for k in bs:
        BKZ.reduction(M, BKZ.Param(block_size=k, flags=BKZ.AUTO_ABORT), float_type=d.get("ft") or None)
        print('bkz',k,'done',file=sys.stderr,flush=True)
        if tgt is not None and any(abs(M[i,M.ncols-1])==tgt for i in range(M.nrows)): break
json.dump([[int(M[i,j]) for j in range(M.ncols)] for i in range(M.nrows)], sys.stdout)
