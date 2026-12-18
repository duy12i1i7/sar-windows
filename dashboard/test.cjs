const { chromium } = require('playwright-core')
const { spawn } = require('node:child_process')
const readline = require('node:readline')
const path = require('node:path')
const assert = require('node:assert/strict')
const [exe, dir, videos] = process.argv.slice(2)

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
    const files=[1,2,3].map(i=>path.resolve(videos,'Drone '+i+'.webm'))
    const click = text => page.getByRole('button',{name:text,exact:true}).click()
    const count = n => page.waitForFunction(n=>document.querySelectorAll('.det-label.found').length===n,n)
    const snap = async name=>{
      await page.screenshot({path:name+'.png'})
      const clipped=await page.locator('.panel,.sidebar,.telemetry-grid,.alert-rows,.detection-list').evaluateAll(items=>
        items.filter(el=>el.scrollHeight>el.clientHeight+3 || el.scrollWidth>el.clientWidth+3)
          .map(el=>[el.className,el.scrollWidth,el.clientWidth,el.scrollHeight,el.clientHeight]))
      assert.deepEqual(clipped,[])
    }
    await page.locator('nav input[type=file]').setInputFiles(files)
    await count(3)
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('video')).every(v=>v.currentTime>.35))
    await click('Tạm dừng')
    await page.waitForSelector('.radar-dot')
    await snap('three')
    const pos=()=>page.locator('video').evaluateAll(v=>v.map(f=>f.currentTime))
    const times=await pos()
    await click('2 CAM')
    await count(1)
    assert.deepEqual(await pos(),times.slice(0,2))
    await page.getByLabel('Nguồn AI').selectOption('1')
    await page.waitForSelector('[data-camera="2"] .found')
    assert.equal(await page.getByLabel('Nguồn radar').inputValue(),'1')
    await page.setViewportSize({width:1280,height:720})
    await snap('two')
    await click('Phát lại')
    await page.waitForFunction(()=>document.querySelector('video').currentTime>.1)
    await click('3 CAM')
    await count(3)
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('video')).every(v=>!v.paused))
    await page.setViewportSize({width:1920,height:1080})
    await snap('wide')
    await page.locator('.choose input').nth(1).setInputFiles({name:'error.mp4',mimeType:'video/mp4',buffer:Buffer.from('bad')})
    await page.waitForSelector('.choose small')
    await count(2)
    await page.locator('.choose input').nth(1).setInputFiles(files[1])
    await count(3)
    assert.deepEqual(errors,[])
    console.log('PASS: YOLO26n x3, 2/3 CAM, positions, AI source, radar, restart, recovery and layout')
  } finally {
    if(browser) await browser.close()
    backend.kill()
  }
}
check().catch(e=>{console.error(e);process.exitCode=1})
