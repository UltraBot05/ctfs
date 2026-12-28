import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(10); finish(10,[mealy(a),trellis(b)])
