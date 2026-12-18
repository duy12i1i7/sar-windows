const {chromium}=require('../dashboard/node_modules/playwright-core')
const fs=require('node:fs')
const path=require('node:path')
const assert=require('node:assert/strict')
const {spawn}=require('node:child_process')
const readline=require('node:readline')
const crypto=require('node:crypto')
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')
const root=path.resolve('check/win')
const runtime=path.join(root,'runtime')
const cache=path.join(process.env.LOCALAPPDATA,'SAR-Windows','H264')
async function check(browser,scenario,force=false) {
  const id=scenario+(force?'-forced':'')
  const inputs=[1,2,3].map(i=>path.join(root,'videos',i+'.mp4'))
  for(const [i,p] of inputs.entries())fs.copyFileSync(path.resolve('samples',scenario,(i+1)+'.mp4'),p)
  const before=inputs.map(hash)
  const backend=spawn(path.join(runtime,'python.exe'),['app.py','--test-server'],{cwd:runtime,stdio:['ignore','pipe','inherit']})
  const page=await browser.newPage({viewport:{width:1366,height:768}})
  try {
    const url=await new Promise((resolve,reject)=>{
      readline.createInterface({input:backend.stdout}).once('line',resolve)
      backend.once('exit',code=>reject(Error('Server exit '+code)))
      backend.on('error',reject)
    })
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    // Simulate an unavailable browser HEVC decoder. FFmpeg still gets the real files.
    if(force) await page.route(/\/[123]\.mp4$/,route=>route.request().method()==='GET'?
      route.fulfill({status:200,contentType:'video/mp4',body:'no decoder'}):route.continue())
    await page.goto(url,{waitUntil:'domcontentloaded'})
    const detected=n=>page.waitForFunction(n=>document.querySelectorAll('.det-label.found').length===n,n,{timeout:45000})
    await detected(3)
    await page.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>v.videoWidth && v.currentTime>.2 && !v.paused && v.loop))
    const state=await page.locator('video').evaluateAll(vs=>vs.map(v=>({converted:v.src.includes('/cache/'),file:v.src.split('/').pop(),time:v.currentTime})))
    console.log(id,JSON.stringify(state),await page.locator('.det-label').allInnerTexts())
    assert.equal(state.length,3)
    if(force) assert.ok(state.every(v=>v.converted))
    if(scenario==='h264') assert.ok(state.every(v=>!v.converted))
    if(scenario==='mixed') assert.ok(!state[0].converted)
    const copies=state.filter(v=>v.converted).map(v=>path.join(cache,v.file))
    const timestamps=copies.map(f=>fs.statSync(f).mtimeMs)
    for (const f of copies) assert.ok(fs.readFileSync(f).includes('avc1'))
    await page.waitForSelector('.radar-dot')
    await page.screenshot({path:id+'.png'})
    await page.keyboard.press('Space')
    await page.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>v.paused))
    await page.keyboard.press('Space')
    await page.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>!v.paused))
    await page.evaluate(()=>document.querySelectorAll('video').forEach(v=>{v.currentTime=v.duration-.3}))
    await page.waitForFunction(()=>[...document.querySelectorAll('video')].every(v=>!v.seeking && v.currentTime<2 && !v.paused),null,{timeout:12000})
    if(force) {
      await page.reload({waitUntil:'domcontentloaded'})
      await detected(3)
      assert.deepEqual(copies.map(f=>fs.statSync(f).mtimeMs),timestamps)
    }
    assert.deepEqual(inputs.map(hash),before)
    assert.deepEqual(errors,[])
    console.log('PASS',id,'YOLO x3, playback, radar, pause/resume, loop, input hashes unchanged')
  } catch(e) {
    console.log(await page.locator('.empty').allInnerTexts())
    await page.screenshot({path:id+'-failure.png'})
    throw e
  } finally {
    await page.close()
    backend.kill()
  }
}
async function main(){
 const browser=await chromium.launch({channel:'msedge'})
 console.log('Edge',browser.version(),process.platform,require('os').release())
 try {
   for(const scenario of ['h264','mixed','hevc']) await check(browser,scenario)
   await check(browser,'hevc',true)
 } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
