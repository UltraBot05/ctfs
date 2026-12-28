def orients(cells):
    out=set()
    for f in range(2):
        c=[(x,y) if not f else (-x,y) for x,y in cells]
        for _ in range(4):
            c=[(y,-x) for x,y in c];mx=min(a for a,b in c);my=min(b for a,b in c)
            out.add(tuple(sorted((a-mx,b-my) for a,b in c)))
    return out
def cover(W,Hh,holes,pieces,anchors):
    """cells as (x,y); returns {id: set of cells}"""
    free={(x,y) for x in range(W) for y in range(Hh)}-set(holes)
    pl={}
    for k,cs in pieces.items():
        pl[k]=[]
        for o in orients(cs):
            for dx in range(W):
                for dy in range(Hh):
                    s=frozenset((a+dx,b+dy) for a,b in o)
                    if s<=free and (anchors is None or tuple(anchors[k]) in s):pl[k].append(s)
    sols=[];used=set();asg={}
    def rec():
        if len(sols)>1:return
        left=free-used
        if not left:sols.append(dict(asg));return
        cell=min(left,key=lambda c:(c[1],c[0]))
        for k in pieces:
            if k in asg:continue
            for s in pl[k]:
                if cell in s and not s&used:
                    asg[k]=s;used.update(s);rec();used.difference_update(s);del asg[k]
    rec();return sols
