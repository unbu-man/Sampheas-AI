const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {title,rows}=require('./browser-data.json')
const url=process.env.VOICE_URL || 'http://127.0.0.1:8767/?mode=voice'
const logs={}
const save=()=>fs.writeFileSync(path.join(__dirname,'browser.json'),JSON.stringify(logs,null,2))
async function rotation(p){
 p.setDefaultTimeout(6500)
 await p.addInitScript(()=>Object.defineProperty(window,'MediaRecorder',{value:undefined}))
 await p.goto(url)
 const seen=new Set(), rounds=[]
 for(let n=0;n<9;n++){
  const button=name=>p.getByRole('button',{name,exact:true})
  await button('Start with text').click()
  const input=p.locator('#voice-transcript')
  await input.fill(title)
  const start=p.waitForResponse(r=>r.url().endsWith('/api/practice/start'))
  await button('Confirm career').click()
  const session=await (await start).json()
  assert.equal(session.role_id,'junior_data_analyst')
  assert.equal(session.reset_history,n===8)
  const qs=session.questions
  const ids=qs.map(q=>q.question_id)
  console.log('round',n+1,ids)
  if(n===8){
   assert.equal(seen.size,30)
   await p.locator('#voice-transcript').waitFor()
   const after=await p.evaluate(()=>JSON.parse(localStorage.getItem('sampheas.voice-questions.v1')).junior_data_analyst)
   assert.deepEqual(after,[ids[0]])
   logs.rotation={rounds,unique:seen.size,reset:session.reset_history,after}
   save()
   return
  }
  rounds.push(ids)
  for(const [i,q] of qs.entries()){
   assert(!seen.has(q.question_id))
   seen.add(q.question_id)
   await p.getByText(`${i+1} of ${qs.length} · ${q.category}`,{exact:true}).waitFor()
   await input.fill(rows.find(r=>r.question_id===q.question_id).answer)
   await button('Send answer').click()
  }
  await p.getByText('Interview review',{exact:true}).waitFor()
  await p.reload()
  await p.getByText('Interview review',{exact:true}).waitFor()
  assert.equal(await p.locator('.voice-review article').count(),qs.length+1)
 }
}
async function audio(p){
 p.setDefaultTimeout(75000)
 const clips=['career.wav','clips/V3-DA-380.webm','second.wav'].map(f=>fs.readFileSync(path.join(__dirname,f)).toString('base64'))
 await p.addInitScript(({clips,ids})=>{
  localStorage.setItem('sampheas.voice-questions.v1',JSON.stringify({junior_data_analyst:ids}))
  let turn=0
  navigator.mediaDevices.getUserMedia=async()=>{
   const ctx=new AudioContext(), dest=ctx.createMediaStreamDestination()
   await ctx.resume()
   const src=ctx.createBufferSource()
   src.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(clips[turn++]),v=>v.charCodeAt(0)).buffer)
   src.connect(dest)
   src.start(ctx.currentTime+.55)
   return dest.stream
  }
 },{clips,ids:rows.map(r=>r.question_id).filter(q=>q!=='V3-DA-380')})
 p.on('response',async res=>{
  if(res.url().endsWith('/api/voice/answer'))console.log('voice answer',res.request().postDataJSON())
 })
 await p.goto(url)
 await p.getByRole('button',{name:'Start conversation'}).click()
 const input=p.locator('#voice-transcript')
 await input.waitFor()
 console.log('spoken career',await input.inputValue())
 await p.getByRole('button',{name:'Confirm career'}).click()
 await p.getByText('1 of 1 · Follow-up',{exact:true}).waitFor()
 await p.getByText('Interview review',{exact:true}).waitFor()
 const turns=await p.evaluate(()=>JSON.parse(localStorage.getItem('sampheas.voice-review.v1')))
 logs.audio=turns;save()
 assert.equal(turns.length,3)
 assert.equal(turns[1].result.follow_up.text,turns[2].prompt.text)
 assert.equal(turns[2].result.follow_up,null)
 assert.ok(turns[0].rawTranscript && turns[0].answer)
 assert.equal(turns[0].role,'Junior Data Analyst')
 for(const t of turns.slice(1))assert.equal(t.answer,t.rawTranscript)
 assert.deepEqual(turns[1].result.matched_checks,['first'])
 assert.deepEqual(turns[2].result.matched_checks,['first','second'])
 await p.reload()
 await p.getByText('Interview review',{exact:true}).waitFor()
 assert.equal(await p.locator('.voice-review article').count(),3)
 logs.reviewReloaded=true; save(); console.log('audio complete',turns[2].result)
}
;(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,args:['--autoplay-policy=no-user-gesture-required','--use-fake-device-for-media-stream']})
 try{
 await Promise.all([rotation,audio].map(async test=>{
  const p=await b.newPage()
  p.on('pageerror',e=>console.log('PAGE ERROR',e))
  try{await test(p);console.log(test.name,'passed')}
  catch(e){console.error(test.name,e,(await p.locator('body').innerText()).slice(0,900));process.exitCode=1}
  finally{await p.close()}
 }))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
