#!/usr/bin/env python3
"""Solve When the Network Went Dark from the challenge ZIP or JSON.

Requires Python 3.9+, numpy, sympy, g++ and GMP development headers.
Tested on x86-64 Linux. No external CTF services or known plaintext needed.
"""
import argparse
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

import numpy as np
from sympy import Matrix, Rational
from sympy.matrices.normalforms import hermite_normal_form
import sympy.polys.matrices.lll as sympy_lll

# Use exact floor: some SymPy versions round large rational values through float.
sympy_lll.mfloor = lambda x: x.numerator // x.denominator

M, N, K, C = 144, 38, 13, 6

# Fast integer lattice reduction helper, compiled automatically.
# All basis row operations use arbitrary-precision GMP integers.
CPP = r"""
#include <bits/stdc++.h>
#include <gmpxx.h>
using namespace std;
using Z=mpz_class; using F=long double;
const int n=144; using Row=vector<Z>; using Mat=vector<Row>;
F mu[n][n], bn[n], bs[n][n];
void gso(const Mat &b){
 for(int i=0;i<n;i++){
  for(int j=0;j<n;j++)bs[i][j]=b[i][j].get_d();
  for(int j=0;j<i;j++){
   F dot=0;for(int l=0;l<n;l++)dot+=bs[i][l]*bs[j][l];
   mu[i][j]=dot/bn[j]; 
   for(int l=0;l<n;l++)bs[i][l]-=mu[i][j]*bs[j][l];
  }
  bn[i]=0;for(int l=0;l<n;l++)bn[i]+=bs[i][l]*bs[i][l];
  if(!isfinite(bn[i])||bn[i]<=0){cerr<<"GSO failure "<<i<<endl;exit(2);}
 }
}
void size_reduce(Mat &b,int k,int j){
 if(fabsl(mu[k][j])<=0.501L) return;
 F r=roundl(mu[k][j]);
 if(fabsl(r)>1e18L){cerr<<"large reduction "<<k<<" "<<j<<" "<<r<<endl;exit(3);}
 long c=(long)r;
 if(c>0) for(int l=0;l<n;l++)mpz_submul_ui(b[k][l].get_mpz_t(),b[j][l].get_mpz_t(),c);
 else for(int l=0;l<n;l++)mpz_addmul_ui(b[k][l].get_mpz_t(),b[j][l].get_mpz_t(),-c);
 for(int l=0;l<j;l++)mu[k][l]-=r*mu[j][l];
 mu[k][j]-=r;
}
void lll(Mat &b,int stage){
 gso(b);
 int k=1;long swaps=0,steps=0; auto st=chrono::steady_clock::now();
 while(k<n){
  steps++;
  size_reduce(b,k,k-1);
  F m=mu[k][k-1];
  if(bn[k]>=((stage<=5 || stage==12 ? 0.99L : 0.85L)-m*m)*bn[k-1]){
   for(int j=k-2;j>=0;j--)size_reduce(b,k,j);
   k++;
  }else{
   F t=bn[k]+m*m*bn[k-1], newm=m*bn[k-1]/t;
   bn[k]=bn[k-1]*bn[k]/t;bn[k-1]=t;
   swap(b[k],b[k-1]);
   for(int j=0;j<k-1;j++)swap(mu[k][j],mu[k-1][j]);
   mu[k][k-1]=newm;
   for(int i=k+1;i<n;i++){
    F x=mu[i][k];mu[i][k]=mu[i][k-1]-m*x;mu[i][k-1]=x+newm*mu[i][k];
   }
   swaps++;k=max(k-1,1);
   if(swaps%5000==0){
    gso(b);

   }
  }
 }
 cerr<<"stage "<<stage<<" done "<<swaps<<" swaps "<<steps<<" steps "<<chrono::duration<double>(chrono::steady_clock::now()-st).count()<<" sec log2 norms ";
 for(int i:{0,5,12,13,25,80,143}){F sum=0;for(auto &a:b[i])sum+=a.get_d()*a.get_d();cerr<<log2l(sum)/2<<" ";}
 cerr<<endl;
}
int inv(int x,int p){int a=1;for(int e=p-2;e;e>>=1,x=(int)((long)x*x%p))if(e&1)a=(int)((long)a*x%p);return a;}
int main(int argc,char**argv){
 ifstream in("constraints.txt");int T,N;in>>T>>N;Mat B(n,Row(n));for(int i=0;i<n;i++)B[i][i]=1;
 int start=argc>1?atoi(argv[1]):0; if(start){ifstream prev("basis"+to_string(start)+".txt");for(auto &row:B)for(auto &a:row)prev>>a;}
 int end=argc>2?atoi(argv[2]):T;
 for(int st=0;st<end;st++){
  int p,r;in>>p>>r;vector<vector<int>> C(n,vector<int>(r)), V(r,vector<int>(n));
  for(auto &v:C)for(auto &x:v)in>>x; if(st<start)continue;
  for(int i=0;i<n;i++){
   int a[n];for(int j=0;j<n;j++)a[j]=mpz_fdiv_ui(B[i][j].get_mpz_t(),p);
   for(int k=0;k<r;k++){long s=0;for(int j=0;j<n;j++)s+=(long)a[j]*C[j][k];V[k][i]=s%p;}
  }
  vector<int> piv,free;int h=0;
  for(int j=0;j<n;j++){
   int k=h;while(k<r&&!V[k][j])k++;
   if(k==r){free.push_back(j);continue;}
   swap(V[k],V[h]);int z=inv(V[h][j],p);
   for(int l=j;l<n;l++)V[h][l]=(long)V[h][l]*z%p;
   for(int i=0;i<r;i++)if(i!=h&&V[i][j]){
    int z=V[i][j];for(int l=j;l<n;l++){int x=(V[i][l]-(long)z*V[h][l])%p;V[i][l]=x<0?x+p:x;}
   }
   piv.push_back(j);h++;
  }
  assert(h==r);
  Mat A; for(int j:piv){Row t=B[j];for(auto &a:t)a*=p;A.push_back(move(t));}
  for(int j:free){
   Row t=B[j];for(int i=0;i<r;i++){
    int z=V[i][j];if(z>p/2)z-=p;
    if(z>0)for(int l=0;l<n;l++)mpz_submul_ui(t[l].get_mpz_t(),B[piv[i]][l].get_mpz_t(),z);
    if(z<0)for(int l=0;l<n;l++)mpz_addmul_ui(t[l].get_mpz_t(),B[piv[i]][l].get_mpz_t(),-z);
   }A.push_back(move(t));
  }
  B=move(A);lll(B,st+1);
  ofstream out("basis"+to_string(st+1)+".txt");for(auto &row:B){for(auto &a:row)out<<a<<" ";out<<"\n";}
 }
}
"""

def read_data(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return json.loads(z.read("recovered_signal.json"))
    return json.loads(path.read_text())


def rref(a, q):
    """Reduced row echelon form over the prime field F_q."""
    a = np.array(a, dtype=np.int64) % q
    pivots, i = [], 0
    for j in range(a.shape[1]):
        nz = np.flatnonzero(a[i:, j])
        if not len(nz):
            continue
        k = i + int(nz[0])
        a[[i, k]] = a[[k, i]]
        a[i] = a[i] * pow(int(a[i, j]), -1, q) % q
        factors = a[:, j].copy()
        factors[i] = 0
        a = (a - factors[:, None] * a[i]) % q
        pivots.append(j)
        i += 1
        if i == a.shape[0]:
            break
    return a, pivots


def write_constraints(data, path):
    """Find a basis of the right nullspace of each public W^T."""
    with path.open("w") as f:
        print(len(data["captures"]), M, file=f)
        for q, rows in data["captures"]:
            rows = sorted(rows)
            ids = [row[0] for row in rows]
            W = np.array([
                [(v * pow(g, -1, q)) % q for v in a + b]
                for t, g, a, b in rows
            ], dtype=np.int64)
            R, pivots = rref(W.T, q)
            assert len(pivots) == N + C
            free = [j for j in range(len(ids)) if j not in pivots]

            # Lift the 132-row constraints to 144 coordinates.
            # The 12 missing timestamps get zero coefficients.
            Z = np.zeros((M, len(free)), dtype=np.int64)
            for k, j in enumerate(free):
                Z[ids[j], k] = 1
                Z[np.array(ids)[pivots], k] = -R[:len(pivots), j] % q
            assert not np.any(W.T @ Z[ids] % q)
            print(q, len(free), file=f)
            for row in Z:
                print(*row, file=f)


def canonical(v):
    return [-x for x in v] if next((x for x in v if x), 1) < 0 else v


def recover_flag(data, basis_path):
    """Saturate the hidden lattice, solve for S, and verify the HMAC."""
    basis = sorted(
        [list(map(int, line.split())) for line in basis_path.read_text().splitlines()],
        key=lambda row: sum(x*x for x in row),
    )
    norms = [round(math.log2(sum(x*x for x in row))/2, 3) for row in basis[:20]]
    print("log2 norms of first 20 vectors:", norms, flush=True)

    # The shortest 13 vectors span the same rational subspace as H.
    # Column HNF removes the extra integer scaling.
    V = Matrix(basis[:K])
    U = hermite_normal_form(V).inv() * V
    assert all(x.q == 1 for x in U)
    L = U.lll(delta=Rational(99, 100))
    print("Squared norms after saturation:", [sum(x*x for x in row) for row in L.tolist()])

    # The six original z-columns have entries only in [-2, 2].
    strains = sorted(set(
        tuple(canonical(list(map(int, row))))
        for row in L.tolist() if max(map(abs, row)) <= 2
    ))
    print("Canonical strains recovered:", len(strains), flush=True)
    if len(strains) != C:
        raise ValueError("The selected vectors do not reveal six strains")
    strains = [list(v) for v in strains]

    H = np.array(L.tolist(), dtype=np.int64).T
    matrices = []
    for q, rows in data["captures"]:
        ids = [t for t, g, a, b in rows]
        A = np.array([a for t, g, a, b in rows], dtype=np.int64)
        g = np.array([g for t, g, a, b in rows], dtype=np.int64)
        B = np.array([b for t, g, a, b in rows], dtype=np.int64)

        # Solve B = A*S + diag(g)*H*E' (mod q).
        W = np.concatenate([A, g[:, None]*H[ids] % q], axis=1)
        R, pivots = rref(np.concatenate([W, B], axis=1), q)
        if pivots != list(range(N+K)):
            raise ValueError("Recovered hidden subspace is not consistent")
        X = R[:N+K, N+K:]
        assert not np.any((W @ X - B) % q)
        matrices.append(X[:N].tolist())

    packed = json.dumps([matrices, strains], separators=(",", ":")).encode()
    key = hashlib.sha256(b"CORDYCEPS/2\0" + packed).digest()
    nonce, ciphertext, tag = map(bytes.fromhex, data["transmission"])
    check = hmac.digest(key, b"verify\0" + nonce + ciphertext, "sha256")
    if not hmac.compare_digest(check, tag):
        raise ValueError("HMAC verification failed")

    print("HMAC verified: True")
    stream = hashlib.shake_256(b"radio\0" + key + nonce).digest(len(ciphertext))
    return bytes(a ^ b for a, b in zip(ciphertext, stream)).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Original challenge ZIP or recovered_signal.json")
    args = parser.parse_args()
    data = read_data(args.input)
    with tempfile.TemporaryDirectory(prefix="network-dark-") as temp:
        folder = Path(temp)
        write_constraints(data, folder / "constraints.txt")
        (folder / "reduce.cpp").write_text(CPP)
        compiler = os.environ.get("CXX", "g++")
        subprocess.run([compiler, "-O3", "-march=native", "reduce.cpp",
                        "-lgmpxx", "-lgmp", "-o", "reduce"], cwd=folder, check=True)
        print("Combining the first 11 captures with LLL...", flush=True)
        subprocess.run(["./reduce", "0", "11"], cwd=folder, check=True)
        try:
            flag = recover_flag(data, folder / "basis11.txt")
        except (ValueError, AssertionError):
            print("Trying all 12 captures...", flush=True)
            subprocess.run(["./reduce", "11", "12"], cwd=folder, check=True)
            flag = recover_flag(data, folder / "basis12.txt")
        print(flag)


if __name__ == "__main__":
    main()
