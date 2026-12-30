import json,sys,asyncio,re,time
from playwright.async_api import async_playwright
html,out,n0,n1=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
PRE=sys.argv[5] if len(sys.argv)>5 else ""
JS="""async m=>{ SIM.boats=[]; SIM.result=null; SIM.tx=null; SIM.lapRes=null; window.postMessage(m,'*');
 for(let i=0;i<300;i++){ await new Promise(r=>setTimeout(r,20)); if(SIM.boats&&SIM.boats.length&&SIM.result&&SIM.tx) break; }
 await new Promise(r=>setTimeout(r,30)); try{simPause()}catch(e){} lapExtend(1);
 const R=SIM.boats.map(o=>{ let c=null,near=1e9; const f=o.fr; for(let i=1;i<f.length;i++){ if(f[i].x>MX-10&&f[i].x<MX+60) near=Math.min(near,Math.hypot(f[i].x-MX,f[i].y)); if(c===null&&f[i-1].y>=0&&f[i].y<0&&f[i].x>MX-3){ const u=f[i-1].y/(f[i-1].y-f[i].y); c=[f[i-1].x+u*(f[i].x-f[i-1].x)-MX,(i-1+u)*DT]; } if(c&&f[i].x<MX-50) break; } return {b:o.b,c:o.c,role:(o.role2||(o.plan&&o.plan.role)||''),x:c&&c[0],t:c&&c[1],near}; });
 return {o:SIM.lapRes.map(x=>x.b).join(''),R} }"""
async def main():
    R=json.load(open("races.json"))[n0:n1]; f=open(out,"w")
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        async def page():
            pg=await br.new_page(); await pg.add_init_script("window.MC_OFF=1;window.__M1EMBED=1;window.__M1LIVE=1;"); await pg.route(re.compile('^https?:'),lambda r:r.abort()); await pg.goto('file://'+html+'?embed=1'); await pg.wait_for_timeout(1200); PRE and await pg.evaluate(PRE); return pg
        pg=await page()
        for i,r in enumerate(R):
            if i and i%120==0: await pg.close(); pg=await page()
            try: v=await asyncio.wait_for(pg.evaluate(JS,r["msg"]),40); f.write(json.dumps(dict(k=r["k"],**v))+"\n"); f.flush()
            except Exception as e: print(str(e)[:150]); await pg.close(); pg=await page()
        await br.close()
asyncio.run(main())
