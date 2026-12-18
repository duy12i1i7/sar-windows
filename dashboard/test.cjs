const { chromium } = require('playwright-core')
const { spawn } = require('node:child_process')
const readline = require('node:readline')
const path = require('node:path')
const assert = require('node:assert/strict')
const [exe, dir] = process.argv.slice(2)

async function check() {
  const backend = spawn(path.resolve(exe), ['app.py','--test-server'],
    {cwd:path.resolve(dir),stdio:['ignore','pipe','inherit']})
  let browser
  try {
    const url = await new Promise((resolve,reject)=>{
      readline.createInterface({input:backend.stdout}).once('line',resolve)
      backend.once('exit', code=>reject(Error('Server exit '+code)))
      backend.on('error',reject)
    })
    browser = await chromium.launch(process.platform==='win32'?{channel:'msedge'}:{executablePath:process.env.CHROME_BIN||'/usr/bin/chromium'})
    const page = await browser.newPage({viewport:{width:1366,height:768}})
    const errors=[]
    page.on('pageerror',err=>{console.error(err);errors.push(err)})
    page.on('console',m=>{if(m.type()==='error') console.log(m.text())})
    await page.goto(url)
    const count = n => page.waitForFunction(n=>document.querySelectorAll('.det-label.found').length===n,n)
    const snap = async name=>{
      await page.screenshot({path:name+'.png'})
      const clipped=await page.locator('.panel,.sidebar,.telemetry-grid,.alert-rows,.detection-list').evaluateAll(items=>
        items.filter(el=>el.scrollHeight>el.clientHeight+3 || el.scrollWidth>el.clientWidth+3)
          .map(el=>[el.className,el.scrollWidth,el.clientWidth,el.scrollHeight,el.clientHeight]))
      assert.deepEqual(clipped,[])
    }
    await page.waitForSelector('video')
    assert.equal(await page.locator('nav, input[type=file], .dash2').count(), 0)
    assert.equal(await page.locator('video').count(),3)
    await count(3)
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('video')).every(
      (v,i)=>v.currentTime>.15 && v.loop && v.muted && !v.paused && (v.src.endsWith('/'+(i+1)+'.mp4') || v.src.includes('/cache/'))))
    await page.waitForSelector('.radar-dot')
    // Check that the bundled converter works even on hosts with native HEVC.
    let conversion
    for(let i=0;i<30;i++){
      conversion=await page.evaluate(async()=> (await fetch('convert/2.mp4',{method:'POST'})).json())
      if(conversion.state==='ready' || conversion.state==='error') break
      await new Promise(r=>setTimeout(r,500))
    }
    assert.equal(conversion.state,'ready')
    const sample=await page.request.get(url+conversion.url,{headers:{Range:'bytes=0-39'}})
    assert.equal(sample.status(),206)
    assert.ok((await sample.body()).includes('ftyp'))
    await snap('three')
    await page.keyboard.press('Space')
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('video')).every(v=>v.paused))
    await page.keyboard.press('Space')
    await page.setViewportSize({width:1920,height:1080})
    await snap('wide')
    const range=await page.request.get(url+'1.mp4',{headers:{Range:'bytes=17-53'}})
    assert.equal(range.status(),206)
    assert.equal((await range.body()).length,37)
    assert.equal((await page.request.get(url+'4.mp4')).status(),404)
    assert.equal((await page.request.get(url+'1.mp4',{headers:{Range:'bytes=99999999999-'}})).status(),416)
    const looped=await page.evaluate(async()=>{
      const v=document.querySelector('video')
      v.currentTime=v.duration-.2
      return new Promise(resolve=>{
        v.ontimeupdate=()=>{if(!v.seeking && v.currentTime<1.5) resolve(true)}
        setTimeout(()=>resolve(false),5000)
      })
    })
    assert.ok(looped)
    const missing=url+'2.mp4'
    await page.route(missing, route=>route.fulfill({status:404}))
    await page.reload()
    await page.getByText('Chờ tệp videos/2.mp4').waitFor()
    await count(2)
    await page.unroute(missing)
    await count(3)
    assert.deepEqual(errors,[])
    console.log('PASS: 3 MP4 autoplay, YOLO26n, automatic loop, radar, byte ranges, missing video and automatic recovery')
  } finally {
    if(browser) await browser.close()
    backend.kill()
  }
}
check().catch(e=>{console.error(e);process.exitCode=1})
