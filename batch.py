import subprocess as sp,concurrent.futures,os
def batch(file,cache,start,end,top,bottom,workers=2):
    cache.mkdir(parents=True,exist_ok=True)
    def run(a):
        b=min(a+120,end)
        dest=cache/f'{a:06d}.tsv'
        if not dest.exists():
            with dest.with_suffix('.tmp').open('w') as f:
                sp.run(['./scan',file,str(a),str(b),str(top),str(bottom)],stdout=f,check=True)
            os.replace(f.name,dest)
        print(f'{b} / {end} 秒',flush=True)
        return dest
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for item in pool.map(run,range(start,end,120)):
            yield item
