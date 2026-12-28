import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
random.seed(1); a,b=load(7); finish(7,[spectrum(a),recurrence(obs(b))])
