"""Small independent aerospace experiments with labelled synthetic inputs."""
import heapq
import math
import secrets
import numpy as np
from PIL import Image, ImageDraw
from .common import write_csv, write_json, manifest
from .security import record_tag, authentic

W, H = 51, 23
START, GOAL = (0,11), (50,11)


def free(cell):
    x,y=cell
    return 0<=x<W and 0<=y<H and not (21<=x<=27 and 5<=y<=16)


def reconstruct(parent,node):
    result=[node]
    while parent[node] is not None:
        node=parent[node]
        result.append(node)
    return result[::-1]


def astar():
    """Shortest four-neighbour route in a 10 m grid."""
    q=[(0,0,START)]
    parent,cost={START:None},{START:0}
    while q:
        _,g,node=heapq.heappop(q)
        if g!=cost[node]:
            continue
        if node==GOAL:
            return reconstruct(parent,node)
        x,y=node
        for nxt in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            ng=g+1
            if free(nxt) and ng<cost.get(nxt,math.inf):
                cost[nxt],parent[nxt]=ng,node
                heapq.heappush(q,(ng+abs(nxt[0]-GOAL[0])+abs(nxt[1]-GOAL[1]),ng,nxt))
    return []


def rrt(seed):
    """Grid-based RRT variant. Each extension adds one collision-checked adjacent cell."""
    rng=np.random.default_rng(seed)
    parent={START:None}
    for i in range(12000):
        target=GOAL if i%5==0 else (int(rng.integers(W)),int(rng.integers(H)))
        nearest=min(parent,key=lambda p: math.dist(p,target))
        if nearest==target:
            continue
        x,y=nearest
        candidates=[p for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1))
                    if free(p) and p not in parent and math.dist(p,target)<math.dist(nearest,target)]
        if candidates:
            nxt=min(candidates,key=lambda p:math.dist(p,target))
            parent[nxt]=nearest
            if nxt==GOAL:
                return reconstruct(parent,nxt)
    return []


def mask_scores(pred,truth):
    tp=int(np.count_nonzero(pred&truth))
    fp=int(np.count_nonzero(pred&~truth))
    fn=int(np.count_nonzero(~pred&truth))
    return {"tp":tp,"fp":fp,"fn":fn,"iou":round(tp/(tp+fp+fn),4) if tp+fp+fn else None}


def mask_panel(path,raw,pred,truth):
    im=Image.new("RGB",(raw.width*3,raw.height+18),"#142731")
    im.paste(raw.convert("RGB"),(0,0))
    for i,mask in enumerate((pred, truth),1):
        im.paste(Image.fromarray(np.uint8(mask)*215).convert("RGB"),(i*raw.width,0))
    pen=ImageDraw.Draw(im)
    for i,label in enumerate(("INPUT","PREDICTED","TRUTH")):
        pen.text((i*raw.width+3,raw.height+2),label,fill="white")
    im.save(path)


def imagery(root,seed):
    rng=np.random.default_rng(seed)
    y,x=np.mgrid[:100,:150]
    flood=((x-80)/38)**2+((y-45)/25)**2<1
    green=rng.normal(np.where(flood,.36,.21),.065)
    nir=rng.normal(np.where(flood,.16,.39),.065)
    ndwi=(green-nir)/np.maximum(green+nir,1e-6)
    predicted=ndwi>0.1
    mask_panel(root/"flood.png",Image.fromarray(np.uint8(np.clip(green*480,0,255))),predicted,flood)
    crack=(abs(y-(38+.17*x+3*np.sin(x/12)))<1.6)&(x>17)&(x<128)
    surface=np.clip(rng.normal(np.where(crack,78,149),13),0,255).astype(np.uint8)
    defect=surface<103
    mask_panel(root/"surface.png",Image.fromarray(surface),defect,crack)
    debris=(x>=82)&(x<88)&(y>=62)&(y<67)
    runway=np.clip(rng.normal(70,6,x.shape),0,255).astype(np.uint8)
    runway[:,73:76]=154
    runway[debris]=174
    # Use a clean calibration frame to suppress fixed painted markings.
    bg=np.full_like(runway,70)
    bg[:,73:76]=154
    found=np.abs(runway.astype(float)-bg)>22
    mask_panel(root/"runway.png",Image.fromarray(runway),found,debris)
    return {"flood_ndwi":mask_scores(predicted,flood),"surface_dark_line":mask_scores(defect,crack),
            "runway_debris":mask_scores(found,debris)}


def research(root,seed):
    paths={"astar":astar(),"rrt_grid":rrt(seed)}
    canvas=Image.new("RGB",(W*10,H*10),"#16303b")
    pen=ImageDraw.Draw(canvas)
    pen.rectangle((210,50,279,169),fill="#716253")
    stats={}
    for (name,points),colour in zip(paths.items(),("#46dbc7","#f3bc70")):
        if points:
            pen.line([(x*10+5,y*10+5) for x,y in points],fill=colour,width=2)
        stats[name]={"found":bool(points),"length_m":(len(points)-1)*10 if points else None}
        write_csv(root/(name+".csv"),[{"east_m":x*10,"north_m":y*10} for x,y in points],["east_m","north_m"])
    canvas.save(root/"routes.png")
    key=secrets.token_bytes(32)
    record={"sequence":8,"altitude_m":20}
    tag=record_tag(record,key)
    results={"source":"synthetic","seed":seed,"route":stats,"imagery":imagery(root,seed),
             "hmac_demo":{"original_verified":authentic(record,tag,key),
                          "changed_record_verified":authentic({**record,"altitude_m":21},tag,key)}}
    write_json(root/"research.json",results)
    write_json(root/"manifest.json",manifest(root))
    return results
