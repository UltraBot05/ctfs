exec(open('r.py').read())
import os
ans=json.load(open('ans.json')) if os.path.exists('ans.json') else []
n=len(ans)+1
t=open_rec(n,disp if not ans else '\n'.join(ans[-1]))
assert t, 'record %d failed to open'%n
if n==18: print('RECORD18',t); sys.exit()
R=parse(t); pickle.dump(R,open('cur.pkl','wb')); print('opened',n); dump(R)
