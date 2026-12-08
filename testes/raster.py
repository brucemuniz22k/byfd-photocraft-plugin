import numpy as np
def centros(shape, loops):
    """Even-odd por centro de pixel (como laço poligonal sem antisserrilhado)."""
    H,W=shape; out=np.zeros(shape,bool)
    ys=np.arange(H)+0.5
    for pts,_ in loops:
        P=np.array(pts+[pts[0]],float)
        for i in range(len(P)-1):
            (x1,y1),(x2,y2)=P[i],P[i+1]
            if y1==y2: continue
            lo,hi=min(y1,y2),max(y1,y2)
            rows=np.nonzero((ys>=lo)&(ys<hi))[0]
            for r in rows:
                y=ys[r]; x=x1+(y-y1)*(x2-x1)/(y2-y1)
                c=int(np.ceil(x-0.5))
                if c<W: out[r,max(c,0):]^=True
    return out
