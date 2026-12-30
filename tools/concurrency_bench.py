import asyncio, time, json, sys, statistics
import httpx
URL="http://127.0.0.1:8010/v1/chat/completions"
async def one(client,i,level):
    body={"model":"soldier","messages":[{"role":"user","content":f"Write a Python function named func_{level}_{i} that returns the integer {i*7+3}, with a one-line docstring. Output only code."}],"max_tokens":96,"reasoning_effort":"none","temperature":0}
    t=time.monotonic()
    try:
        r=await client.post(URL,json=body)
        dt=time.monotonic()-t
        if r.status_code!=200: return (False,dt,0,r.status_code,r.text[:120])
        d=r.json(); u=d.get("usage",{}); return (True,dt,u.get("completion_tokens",0),r.status_code,u.get("generation_tokens_per_second"))
    except Exception as e:
        return (False,time.monotonic()-t,0,-1,repr(e)[:120])
async def bench(level,client):
    t0=time.monotonic(); res=await asyncio.gather(*[one(client,i,level) for i in range(level)]); wall=time.monotonic()-t0
    ok=[r for r in res if r[0]]; toks=sum(r[2] for r in ok); lat=sorted(r[1] for r in ok)
    print(f"conc={level:2d} wall={wall:6.2f}s ok={len(ok)}/{level} out_tokens={toks} aggregate={toks/wall:7.1f} tok/s per_req_median={statistics.median(lat):5.2f}s p95={lat[int(0.95*len(lat))-1]:5.2f}s max={lat[-1]:5.2f}s", flush=True)
    if len(ok)<level: print("  failures:",[r for r in res if not r[0]][:3], flush=True)
async def main():
    levels=[int(x) for x in sys.argv[1:]] or [1,4,8,16,32,64]
    limits=httpx.Limits(max_connections=256,max_keepalive_connections=128)
    async with httpx.AsyncClient(timeout=httpx.Timeout(None,connect=10.0),limits=limits) as client:
        # warm-up already loaded; one tiny request
        await one(client,-1,0)
        for lv in levels:
            await bench(lv,client)
            await asyncio.sleep(1)
asyncio.run(main())
