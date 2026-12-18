// Persistent players keep their positions when React switches layouts.
export const feeds = [0,1,2].map(id => {
  const video = document.createElement('video')
  video.muted = true
  video.loop = true
  video.playsInline = true
  const feed = {id,video,name:'',generation:0,result:null,error:''}
  video.onerror = () => { feed.error='Không đọc được tệp. Thử MP4 H.264 hoặc WebM.'; feed.result=null }
  return feed
})

export function load(feed, file) {
  if(!file) return
  const v = feed.video
  v.pause()
  if(v.src) URL.revokeObjectURL(v.src)
  Object.assign(feed,{name:file.name,error:'',result:null,generation:feed.generation+1})
  v.src = URL.createObjectURL(file)
}

export function play(feed) {
  const generation=feed.generation
  if(feed.name && !feed.error) feed.video.play().catch(e=>{
    if(e.name!=='AbortError' && feed.generation===generation)
      feed.error='Không phát được video. Thử MP4 H.264 hoặc WebM.'
  })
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
  if(v.readyState<2 || v.seeking || feed.error || feed.result?.at===at) return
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
export function start(active,refresh) {
  let stopped=false, timer
  const ping=()=>fetch('ping',{method:'POST'}).catch(()=>refresh(true))
  const close=()=>navigator.sendBeacon('closed','')
  window.addEventListener('pagehide',close)
  const pulse=setInterval(ping,10000)
  ping()
  async function round(){
    const start=performance.now()
    try {
      for(const feed of feeds.slice(0,active.current)){
        if(stopped) return
        await detect(feed)
      }
      refresh(false)
    } catch {refresh(true)}
    if(!stopped) timer=setTimeout(round,Math.max(8,160-performance.now()+start))
  }
  round()
  return ()=>{stopped=true;window.removeEventListener("pagehide",close);clearTimeout(timer);clearInterval(pulse)}
}
