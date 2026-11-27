#!/usr/bin/env python3
"""Small standard-library load generator; target rates are scheduled request starts per second."""
import argparse, json, statistics, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

def one(url, key, value):
    payload=json.dumps({"service":"loadtest","name":"load_ms","value":value}).encode()
    req=urllib.request.Request(url+"/api/v1/metrics",data=payload,headers={"Content-Type":"application/json","X-API-Key":key},method="POST")
    started=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=10) as resp: status=resp.status; resp.read()
    except urllib.error.HTTPError as e: status=e.code
    except Exception: status=0
    return (time.perf_counter()-started)*1000,status

def run_level(name, rate, seconds, base, key):
    total=rate*seconds; lat=[]; errors=0; start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=min(rate,40)) as pool:
        futures=[]
        for i in range(total):
            due=start+i/rate
            delay=due-time.perf_counter()
            if delay>0: time.sleep(delay)
            futures.append(pool.submit(one,base,key,80+(i%25)))
        for future in as_completed(futures):
            ms,status=future.result(); lat.append(ms); errors += status not in (200,201)
    elapsed=time.perf_counter()-start; ordered=sorted(lat)
    pct=lambda p: round(ordered[min(len(ordered)-1,int((len(ordered)-1)*p))],2)
    return {"level":name,"target_rps":rate,"duration_s":seconds,"requests":len(lat),"throughput_rps":round(len(lat)/elapsed,2),"p50_ms":pct(.50),"p95_ms":pct(.95),"errors":errors}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--base-url',default='http://localhost:8000'); p.add_argument('--api-key',default='demo-service-key'); p.add_argument('--seconds',type=int,default=10); p.add_argument('--output',default='loadtest/results.json'); a=p.parse_args()
    results=[run_level(n,r,a.seconds,a.base_url.rstrip('/'),a.api_key) for n,r in [('low',2),('medium',10),('high',30)]]
    output={"timestamp_utc":datetime.now(timezone.utc).isoformat(),"base_url":a.base_url,"results":results}
    with open(a.output,'w') as f: json.dump(output,f,indent=2)
    print(json.dumps(output,indent=2))
if __name__=='__main__': main()
