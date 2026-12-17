const {chromium}=require('playwright'), assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url')
;(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined})
 try{
 const p=await b.newPage()
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 await p.goto(pathToFileURL(path.resolve(__dirname,'Inside-Sampheas.html')).href)
 assert.deepEqual(errors,[])
 const text=()=>p.innerText('#view')
 assert.match(await text(),/98.18%/)
 for (const width of [1260,390]){
  await p.setViewportSize({width,height:850})
  for(const tab of ['job','beh','arch']){
   await p.click('#'+tab)
   if(tab=='arch'){assert.match(await text(),/3-, 4- and 5-grams/);continue}
   const options=await p.locator('option').evaluateAll(a=>a.map(el=>el.value))
   assert.equal(options.length,17)
   for(const code of options){
    await p.selectOption('#role',code)
    assert.ok((await text()).includes(code+'-'))
    if(tab=='job')assert.equal(await p.locator('.rank').count(),17)
    if(tab=='beh'&&['DA','DM'].includes(code)){
     const before=await text()
     await p.click('#sim')
     assert.notEqual(await text(),before)
     if(code=='DM')assert.ok((await text()).includes('ជូនដំណឹងទៅក្រុមលក់ឱ្យប្រើថ្ងៃដូចគ្នា'))
     await p.click('#saved')
     assert.equal(await text(),before)
    }
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),tab+code)
   }
  }
 }
 assert.deepEqual(errors,[])
 console.log('17 roles × 2 paths × 2 widths verified. Both experiments reversible.')
 }finally{await b.close()}
})().catch(e=>{console.error(e); process.exit(1)})
