"""Local MP4 -> SRT. Uses ffprobe for track routing, AVFoundation/Vision for hard subs."""
from pathlib import Path
import subprocess as sp,json,sys,hashlib,argparse,tempfile,re,os
from merge import save, merge, events, key
from batch import batch
ROOT=Path(__file__).resolve().parent

def embedded(movie,stream):
    result=sp.run(['ffmpeg','-v','error','-i',movie,'-map',f"0:{stream['index']}",'-c:s','srt','-f','srt','-'],capture_output=True)
    if result.returncode:return []
    rows=[]
    for block in re.split(r'\n\s*\n',result.stdout.decode('utf8','replace').replace('\r','').strip()):
        lines=block.splitlines()
        if len(lines)<3:continue
        time=re.findall(r'(\d+):(\d+):(\d+),(\d+)',lines[1])
        if len(time)!=2:continue
        a,b=[int(h)*3600+int(m)*60+int(s)+int(ms)/1000 for h,m,s,ms in time]
        text=re.sub(r'<[^>]*>|\{\\[^}]*\}','', '\n'.join(lines[2:])).strip()
        if not text or b<=a:continue
        if rows and key(text) and key(text)==key(rows[-1][2]) and a<=rows[-1][1]+.08:
            rows[-1][1]=max(b,rows[-1][1])
        else:rows.append([a,b,text])
    return rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('movie',type=Path)
    parser.add_argument('-o',type=Path)
    parser.add_argument('--top',type=float,default=.60)
    parser.add_argument('--bottom',type=float,default=.98)
    parser.add_argument('--ocr',action='store_true')
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    movie=args.movie.resolve()
    dest=(args.o or movie.with_suffix('.zh.srt')).resolve()
    if dest.suffix.lower()!='.srt' or dest==movie:parser.error('输出文件需为独立 SRT')
    if not 0<=args.top<args.bottom<=1 or args.bottom-args.top<.03:parser.error('识别区间无效')
    os.chdir(ROOT)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',movie]))
    tracks=[s for s in info['streams'] if s['codec_type']=='subtitle']
    def priority(s):
        desc=str(s.get('tags',{})).lower()
        return (bool(re.search('chi|zho|zh-|中文|cmn|chs|cht',desc)),bool(re.search('简体|hans|chs',desc)),not s.get('disposition',{}).get('forced'))
    print('检测到字幕轨',len(tracks))
    if not args.ocr:
        for track in sorted(tracks,key=priority,reverse=True):
            rows=embedded(movie,track)
            if rows and sum(bool(re.search('[一-鿿]',r[2])) for r in rows)>=len(rows)*.25:
                save(rows,dest)
                print('已导出文本轨',track['index'],len(rows),'条',dest)
                return
    print('使用本机 Vision 识别画面，分段缓存可续跑')
    if not Path('scan').exists() or Path('scan').stat().st_mtime<Path('Scan.swift').stat().st_mtime:
        sp.run(['swiftc','-O','-suppress-warnings','Scan.swift','-o','scan'],check=True)
    stat=movie.stat()
    tag=hashlib.sha256(str((movie,stat.st_size,stat.st_mtime_ns,args.top,args.bottom,Path('Scan.swift').read_bytes())).encode()).hexdigest()[:20]
    folder=ROOT/'.ocr'/tag
    paths=list(batch(movie,folder,0,int(float(info['format']['duration']))+1,args.top,args.bottom,args.jobs))
    rows=merge(events(paths))
    if not rows:sys.exit('未找到中文，请检查画面范围或字幕轨类型')
    save(rows,dest)
    print('已导出',len(rows),'条',dest)
if __name__=='__main__':main()
