"""Merge adjacent OCR observations, retaining the strongest spelling."""
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
import re,sys,os

def stamp(t):
    s,ms=divmod(round(t*1000),1000)
    m,s=divmod(s,60)
    return f'{m//60:02}:{m%60:02}:{s:02},{ms:03}'

def key(text):
    return re.sub(r'[^\w]','',text).lower()

def similar(a,b):
    a,b=key(a),key(b)
    if a==b:return True
    if min(len(a),len(b))<3:return False
    return SequenceMatcher(None,a,b,autojunk=False).ratio()>=.78

def events(paths):
    for path in paths:
        for row in path.read_text().splitlines():
            edge,t,text=row.split('\t',2)
            yield float(edge),float(t),text.strip(' /|，。！、·').replace('⋯','…')

def merge(rows):
    groups=[]
    active=None
    for edge,t,text in rows:
        if active and (not text or not similar(active[2].most_common(1)[0][0],text)):
            active[1]=edge
            active=None
        if not text:continue
        if active is None:
            active=[edge,t,Counter()]
            groups.append(active)
        active[2][text]+=1
        active[1]=t
    kept=[]
    for a,b,votes in groups:
        if b-a<.265:continue
        best=max(votes,key=lambda k:(votes[k],len(key(k))))
        if kept and a-kept[-1][1]<=.41 and similar(kept[-1][2],best):
            prev=kept[-1]
            prev[1]=b
            prev[3].update(votes)
            prev[2]=max(prev[3],key=lambda k:(prev[3][k],len(key(k))))
        else:kept.append([a,b,best,votes])
    return kept

def save(rows,dest):
    dest=Path(dest)
    tmp=dest.with_suffix('.srt.part')
    with tmp.open('w',encoding='utf-8') as f:
        for i,(a,b,text,*_) in enumerate(rows,1):
            f.write(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n')
    os.replace(tmp,dest)

if __name__=='__main__':
    rows=merge(events(sorted(Path(sys.argv[1]).glob('*.tsv'))))
    save(rows,sys.argv[2])
    print(len(rows),'条字幕',flush=True)
