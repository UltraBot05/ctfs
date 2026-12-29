import json, sys, time
from fpylll import IntegerMatrix, BKZ, LLL
ft = sys.argv[1]
M = IntegerMatrix.from_matrix(json.load(open('lll.json')))
print("rows", M.nrows, "zero rows", sum(1 for i in range(M.nrows) if not any(M[i])), flush=True)
t = time.time()
kw = {"float_type": ft}
if ft == "mpfr": kw["precision"] = 150
BKZ.reduction(M, BKZ.Param(block_size=10, max_loops=1, flags=BKZ.MAX_LOOPS), **kw)
print(ft, "ok", round(time.time()-t), "s, shortest", min(sum(v*v for v in M[i])**.5 for i in range(M.nrows) if any(M[i])), flush=True)
