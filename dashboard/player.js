// Fixed slots match the videos directory next to SAR.exe.
export const feeds = [0,1,2].map(id => {
  const video = document.createElement('video')
  video.muted = true
  video.loop = true
  video.playsInline = true
  const feed = {id,video,name:(id+1)+'.mp4',generation:0,result:null,error:''}
  video.onerror = () => fallback(feed)
  video.onloadedmetadata = () => {
    if (!video.videoWidth) fallback(feed) // Audio track only.
  }
  return feed
})

async function fallback(feed) {
  if(feed.converting || feed.error) return
  feed.result=null
  if(feed.compatible) {
    feed.error='Không phát được bản H.264. Kiểm tra Edge hoặc Chrome.'
    return
  }
  feed.converting=true
  feed.generation++
  feed.video.pause()
  feed.video.removeAttribute('src')
  feed.video.load()
  feed.message='Đang chuẩn bị bản H.264…'
  try {
    while(true) {
      const resp=await fetch('convert/'+feed.name,{method:'POST',signal:AbortSignal.timeout(8000)})
      if(!resp.ok) throw Error('convert')
      const info=await resp.json()
      if(info.state==='ready') {
        feed.compatible=true
        feed.converting=false
        feed.message=''
        feed.video.src=info.url
        play(feed)
        return
      }
      if(info.state==='missing' || info.state==='error'){
        feed.error=info.state==='missing'?'Chờ tệp videos/'+feed.name:'Không đọc được '+feed.name+' · Kiểm tra tệp và dung lượng ổ đĩa'
        return
      }
      feed.message=info.state==='waiting'?'Đang đợi chuyển H.264…':'Đang chuyển H.264 · đã xử lý '+info.seconds+' giây video'
      await new Promise(resolve=>setTimeout(resolve,1000))
    }
  }catch {
    feed.error='Không kết nối được bộ chuyển video'
  }finally {
    feed.converting=false
  }
}

let paused = false
function play(feed) {
  if(!paused && feed.video.src && !feed.error) feed.video.play().catch(e=>{
    if(e.name!=='AbortError') fallback(feed)
  })
}

export function toggle() {
  paused=!paused
  for(const feed of feeds) paused ? feed.video.pause() : play(feed)
}

async function open(feed) {
  try {
    const file=await fetch(feed.name,{method:'HEAD'})
    if(!file.ok) {
      feed.error='Chờ tệp videos/'+feed.name
      return
    }
    feed.generation++
    feed.error=''
    feed.result=null
    feed.compatible=false
    feed.message=""
    feed.video.src=feed.name
    play(feed)
  } catch {
    feed.error='Không thể mở videos/'+feed.name
  }
}

export function current(feed){
  const result=feed.result
  return result && !feed.error && Math.abs(result.at-feed.video.currentTime)<0.9 ? result : null
}

const frame = document.createElement('canvas')
frame.width=frame.height=512
const ctx=frame.getContext('2d',{willReadFrequently:true})
async function detect(feed) {
  const {video:v,generation}=feed
  const at=v.currentTime
  if(!v.videoWidth || feed.converting || v.readyState<2 || v.seeking || feed.error || feed.result?.at===at) return
  const scale=512/Math.max(v.videoWidth,v.videoHeight)
  const w=Math.max(1,Math.round(v.videoWidth*scale)),h=Math.max(1,Math.round(v.videoHeight*scale))
  const x=Math.floor((512-w)/2),y=Math.floor((512-h)/2)
  ctx.fillStyle='#727272'
  ctx.fillRect(0,0,512,512)
  ctx.drawImage(v,x,y,w,h)
  const response=await fetch('detect',{method:'POST',body:ctx.getImageData(0,0,512,512).data,
    signal:AbortSignal.timeout(6000)})
  if(!response.ok) throw new Error('YOLO26n')
  const boxes=await response.json()
  if(generation!==feed.generation || feed.error) return
  const snapshot=document.createElement('canvas')
  snapshot.width=w; snapshot.height=h
  const draw=snapshot.getContext('2d')
  draw.drawImage(frame,x,y,w,h,0,0,w,h)
  draw.lineWidth=2; draw.font='bold 13px sans-serif'
  const objects=boxes.map(([a,b,c,d,p])=>{
    const left=a-x, top=b-y
    draw.fillStyle=draw.strokeStyle='#00ff88'
    draw.strokeRect(left,top,c-a,d-b)
    draw.fillRect(left,Math.max(0,top-18),38,18)
    draw.fillStyle='#051414'
    draw.fillText(Math.round(p*100)+'%',left+3,Math.max(0,top-18)+14)
    return {label:'person',cx:(a+c-2*x)/(2*w),by:(d-y)/h,conf:p}
  })
  feed.result={snapshot,objects,at,count:objects.length}
}

// Only one inference in flight. Never queue decoded video frames.
export function start(refresh) {
  let stopped=false, timer
  feeds.forEach(open)
  const retry=setInterval(()=>{
    for(const f of feeds) if(f.error && !f.converting && !f.compatible) open(f)
  },4000)
  const ping=()=>fetch('ping',{method:'POST'}).catch(()=>refresh(true))
  const close=()=>navigator.sendBeacon('closed','')
  window.addEventListener('pagehide',close)
  const pulse=setInterval(ping,10000)
  ping()
  async function round(){
    const start=performance.now()
    try {
      for(const feed of feeds){
        if(stopped) return
        await detect(feed)
      }
      refresh(false)
    } catch {refresh(true)}
    if(!stopped) timer=setTimeout(round,Math.max(8,160-performance.now()+start))
  }
  round()
  return ()=>{stopped=true;window.removeEventListener("pagehide",close);clearTimeout(timer);clearInterval(pulse);clearInterval(retry)}
}
