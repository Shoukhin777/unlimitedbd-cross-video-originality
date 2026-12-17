"""Pure, offline audit logic. No external service calls."""
from datetime import datetime, timezone
import math,statistics

def integer(v, low=0, high=10**12):
    if type(v) is not int or not low<=v<=high: raise ValueError("invalid integer")
    return v

def number(v, low, high):
    if type(v) not in (int,float) or not low<=v<=high or not math.isfinite(v): raise ValueError("invalid number")
    return v

def sequence(v, limit=10000):
    if not isinstance(v,list) or len(v)>limit: raise ValueError("invalid list")
    return v

def label(v):
    if not isinstance(v,str) or not v.strip() or len(v)>256: raise ValueError("invalid identifier")
    return v

def digest(v):
    if not isinstance(v,str) or len(v)!=64 or any(c not in "0123456789abcdef" for c in v): raise ValueError("invalid SHA256")
    return v

def instant(v):
    if not isinstance(v,str): raise ValueError("invalid timestamp")
    t=datetime.fromisoformat(v.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def frame_rows(rows, size=None, limit=1800):
    rows=sequence(rows,limit)
    if not rows: raise ValueError("empty frames")
    if not isinstance(rows[0],list): raise ValueError("invalid frame")
    n=len(rows[0]) if size is None else size
    if not 1<=n<=65536: raise ValueError("invalid frame size")
    if n*len(rows)>2000000: raise ValueError("too many pixels")
    for f in rows:
        if not isinstance(f,list) or len(f)!=n or any(type(x) is not int or not 0<=x<=255 for x in f):
            raise ValueError("invalid pixels")
    return rows

def pcm(s):
    if not isinstance(s,list) or not 1<=len(s)<=1440000 or any(type(x) is not int or not -32768<=x<=32767 for x in s):
        raise ValueError("invalid PCM")
    return s
def audit(d):
    def fingerprints(rows):
        out=[]
        for f in frame_rows(rows,72,300):
            if statistics.pstdev(f)<8:
                out.append(None);continue
            def hashof(p):
                v=0
                for y in range(8):
                    for x in range(8): v=(v<<1)|int(p[y*9+x]>p[y*9+x+1])
                return v
            mirror=[f[y*9+8-x] for y in range(8) for x in range(9)]
            out.append((hashof(f),hashof(mirror)))
        return out
    cutoff=integer(d.get("max_distance",5),0,16)
    a=fingerprints(d["candidate"]); b=fingerprints(d["reference"])
    matches=[]
    for i,x in enumerate(a):
        if x is None: continue
        for j,y in enumerate(b):
            if y is not None and min((x[0]^z).bit_count() for z in y)<=cutoff:
                matches.append({"candidate_index":i,"reference_index":j});break
    usable=sum(x is not None for x in a)
    return {"state":"measured" if usable and any(x is not None for x in b) else "insufficient_evidence",
            "match_fraction":len(matches)/usable if usable else None,"matches":matches}

from media_io import decode_frames,decode_audio,probe,ffjson,local_file

def from_media(path,reference=None):
    if reference is None: raise ValueError("reference clip required")
    return {"candidate":decode_frames(path,9,8,fps=2,max_frames=300),"reference":decode_frames(reference,9,8,fps=2,max_frames=300),"max_distance":5}
