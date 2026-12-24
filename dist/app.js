function predict(k,text){
 const [idf,terms,trees,b,a,c]=models[k], counts=new Map(), words=text.toLowerCase().match(/[\p{L}\p{N}_]{2,}/gu)||[]
 words.forEach((w,i)=>{for(const x of [w,i?words[i-1]+' '+w:'']) if(Object.hasOwn(idf,x))counts.set(x,(counts.get(x)||0)+1)})
 let norm=0
 for(const [x,n] of counts){let v=Math.fround(Math.fround(1+({7:1.9459102153778076,37:3.6109180450439453,47:3.8501477241516113}[n]??Math.fround(Math.log(n))))*idf[x]);counts.set(x,v);norm+=Math.fround(v*v)}
 let sum=b
 for(const tree of trees){
 let node=tree[0]
 while(node.length>1){let [f,z,l,r,left]=node,x=counts.get(terms[f]);node=tree[(x===undefined?left:Math.fround(x/Math.sqrt(norm))<Math.fround(z))?l:r]}
 sum+=node[0]
 }
 return 1/(1+Math.exp(-a*sum-c))
}
const samples={
'Romance scam':["Hey, I’ve really enjoyed getting to know you. Can we talk for a minute?","Of course! What’s on your mind?","I’m stuck at the airport. My bank blocked my card and I need your help urgently.","Oh no, are you okay? How can I help?","Could you send me $500 for a new ticket? I’ll pay you back tomorrow.","Okay, I can do that. Where should I send it?","Please keep this between us. I’m embarrassed to ask.","I understand, I won’t tell anyone.","Can you make the transfer right now?","Yes, I’ll send it now."],
'Bank impersonation':["This is the fraud department. We noticed unusual activity on your account.","Which bank are you calling from?","Your account will be blocked unless you verify your identity immediately.","Can you give me a reference number?","Please share the verification code we sent you.","I will not share any codes.","You must do it right now.","I’ll call the official number on my card.","Your money is at risk.","No, I need to verify this independently."],
'Job offer':["Hi! Are you looking for remote work?","Yes, what is the position?","We pay $300 per day for product reviews.","What do I need to start?","There is a refundable deposit of $80 to activate your account.","Okay, I’m interested.","You must pay now to secure your spot.","Sure, how do I pay?","Buy a gift card and send me the code.","Okay, I’ll buy one now."]
}
function transcript(arr){return arr.map(([n,t])=>(n?'victim':'attacker')+': '+t).join('\n')}
const steps=[2,5,10]




// UI
const $=id=>document.getElementById(id), esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const paths={
scan:'M3 8V5Q3 3 5 3H8M16 3H19Q21 3 21 5V8M21 16V19Q21 21 19 21H16M8 21H5Q3 21 3 19V16M3 12H21',
bookmark:'M6 3H18V21L12 17L6 21Z',chart:'M4 20V12M12 20V4M20 20V8',moon:'M21 13A9 9 0 1 1 11 3A8 8 0 0 0 21 13Z',help:'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M9 9A3 3 0 1 1 13 12Q12 12 12 14M12 17v.2',info:'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M12 11V16M12 7v.3',
layers:'M2 7L12 2L22 7L12 12ZM2 12L12 17L22 12M2 17L12 22L22 17',down:'M6 9L12 15L18 9',play:'M6 4L20 12L6 20Z',pause:'M7 4V20M17 4V20',upload:'M4 15V21H20V15M12 16V3M6 9L12 3L18 9',download:'M4 16V21H20V16M12 3V16M6 10L12 16L18 10',plus:'M4 12H20M12 4V20',chat:'M21 13Q21 17 17 17H10L4 21V7Q4 3 8 3H17Q21 3 21 7ZM8 8H17M8 12H14',edit:'M14 5L19 10M4 20L5 15L17 3Q18 2 19 3L21 5Q22 6 21 7L9 19ZM13 21H21',send:'M2 10L22 2L14 22L11 13ZM11 13L22 2',pulse:'M1 12H7L10 3L15 21L18 12H23',flag:'M5 22V4Q8 1 13 4T21 4V15Q18 17 13 15T5 15',lock:'M5 10H19V21H5ZM8 10V7A4 4 0 0 1 16 7V10',user:'M16 8A4 4 0 1 1 8 8A4 4 0 1 1 16 8M4 21C4 12 20 12 20 21',warn:'M12 3L22 21H2ZM12 10V14M12 17V17.2'}
const icon=(n,size=18)=>'<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[n]+'"/></svg>'
document.querySelectorAll('i').forEach(e=>e.innerHTML=icon(e.dataset.i,e.closest('h2')?22:18))
function art(){
 const el=document.querySelector('canvas'),w=el.clientWidth,h=el.clientHeight;if(!w)return
 el.width=w*2;el.height=h*2
 const g=el.getContext('2d');g.scale(2,2)
 const width=Math.min(620,w*.6),start=w-width
 for(let j=0;j<42;j++){
 g.beginPath()
 for(let x=0;x<=width;x+=2){
 let u=x/width,y=h*(.69+.26*Math.sin(6*u+j*.041)+.22*Math.sin(10*u-1.5+j*.018)+(j-20)*.009-.32*u)
 g.lineTo(start+x,y)}
 let c=g.createLinearGradient(start,0,w,0);c.addColorStop(0,'#ff795500');c.addColorStop(.42,'#ff755b66');c.addColorStop(1,'#f3614eb0');g.strokeStyle=c;g.lineWidth=.85;g.stroke()
 }
 g.translate(w-width*(w<520?.38:.32),h*.5)
 for(let r of [74,103,135]){g.beginPath();g.arc(0,0,r,0,7);g.strokeStyle='#f576503d';g.stroke()}
 for(let [x,y,r] of [[-129,-39,4],[99,-28,5],[-70,24,4],[127,46,3],[-198,-14,3]]){g.beginPath();g.arc(x,y,r,0,7);g.fillStyle='#ff725c';g.fill();g.strokeStyle='white';g.lineWidth=1.5;g.stroke()}
 g.rotate(.14);g.scale(Math.min(.93,w/620),Math.min(.93,w/620))
 let shield=new Path2D('M0 -54 Q20 -43 45 -39 Q51 -38 50 -30 L48 -4 Q45 33 0 58 Q-45 33 -48 -4 L-50 -30 Q-51 -38 -45 -39 Q-20 -43 0 -54Z')
 g.shadowColor='#ba311947';g.shadowBlur=24;g.shadowOffsetY=10;g.fillStyle='#fff9f7';g.fill(shield);g.shadowColor='transparent'
 g.scale(.84,.84);let grad=g.createLinearGradient(-30,-50,25,50);grad.addColorStop(0,'#ff9276');grad.addColorStop(1,'#ee372c');g.fillStyle=grad;g.fill(shield)
 g.strokeStyle='white';g.lineCap='round';g.lineJoin='round';g.lineWidth=5;g.stroke(new Path2D('M-30 0H-16L-8 -21L4 18L13 -3H29'))
}
new ResizeObserver(art).observe(document.querySelector('canvas'))
$('theme').onclick=()=>document.body.classList.toggle('dark')
let chat=[],name='',shown=0,timer,historyList=[],scores={},liveK=0,liveScore,xgbMs=null,flagList=[],aiFlags=[],aiHistory=[],aiBusy=false
const liveStep=n=>n<=2?2:n<=5?5:10
function renderFlags(){
 const log=$('messages'),buttons=[]
 for(const x of [...new Set(flagList.map(([l,i])=>l+' · Message '+(i+1)))]){
  const idx=+x.split(' ').at(-1)-1
  buttons.push('<button class="border" data-msg="'+idx+'">'+esc(x)+'</button>')
 }
 for(const f of aiFlags){
  buttons.push('<button class="border ai-flag" data-msg="'+(f.message-1)+'" title="'+esc(f.reason||'')+'">GenAI: '+esc(f.label)+' · Message '+f.message+'</button>')
 }
 $('flags').innerHTML=buttons.join('')||'No matching phrases in sender messages.'
 for(let b of $('flags').children)b.onclick=()=>log.children[+b.dataset.msg]?.scrollIntoView({behavior:'smooth',block:'center'})
}
const roles=['Sender','Recipient'],rules=[['Urgency',/\b(urgent(?:ly)?|immediately|right now|pay now|asap|within an hour)\b/gi],['Money request',/(?:\$[\d,]+|\b(?:send me|deposit|gift card|wire transfer|make the transfer|pay you back)\b)/gi],['Secrecy',/\b(keep this between us|don.?t tell anyone|secret|just between us)\b/gi],['Private information',/\b(verification code|otp|password|pin|bank details)\b/gi]]
const sel=$('samples')
sel.innerHTML=Object.keys(samples).map(s=>'<option value="'+s+'">Sample: '+s+'</option>').join('')+'<option disabled value="">Custom chat</option>'
function stop(){clearInterval(timer);timer=null;$('replay').innerHTML=icon('play')+(shown<chat.length?'Resume':'Replay')}
function load(arr,n=''){chat=arr;shown=arr.length;name=n;sel.value=n;stop();render();$('messages').scrollTop=0;$('message').value=''}
function sample(n){load(samples[n].map((x,i)=>[i%2,x]),n)}
sel.onchange=()=>sample(sel.value)
function render(){
 const arr=chat.slice(0,shown),log=$('messages')
 $('count').textContent=shown+' message'+(shown===1?'':'s')
 $('state').textContent=timer?'Replaying':shown<2?'Waiting':'Live analysis'
 $('speaker').selectedIndex=shown?1-arr.at(-1)[0]:0
 scores={}
 let dt=0
 for(let k of steps)if(k<=shown){const s=performance.now();scores[k]=Math.round(100*predict(k,transcript(arr.slice(0,k))));if(k===shown)dt=performance.now()-s}
 liveK=shown>=2?liveStep(shown):0
 if(liveK&&scores[shown]===undefined){const s=performance.now();liveScore=Math.round(100*predict(liveK,transcript(arr)));dt=performance.now()-s}
 else liveScore=liveK?scores[shown]:undefined
 xgbMs=liveK?(dt<1?dt.toFixed(1):String(Math.round(dt))):null
 aiFlags=aiFlags.filter(f=>f.message>=1&&f.message<=arr.length&&arr[f.message-1][1].toLowerCase().includes(f.phrase.toLowerCase()))
 flagList=[]
 log.innerHTML=arr.map(([n,t],i)=>{
 let copy=esc(t)
 if(!n)for(let [label,re] of rules)copy=copy.replace(re,m=>{flagList.push([label,i]);return '<mark>'+m+'</mark>'})
 for(const f of aiFlags){
  if(f.message===i+1&&f.phrase){
   const safe=esc(f.phrase).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')
   copy=copy.replace(new RegExp('(?![^<]*>)'+safe,'gi'),m=>'<mark class="ai-mark" title="'+esc(f.label)+'">'+m+'</mark>')
  }
 }
 return '<div class="msg '+(n?'right':'')+'"><div class="avatar">'+icon('user',20)+'</div><div class="bubble"><div class="meta"><b>'+roles[n]+'</b> #'+(i+1)+'</div><div class="copy">'+copy+'</div></div></div>'
 }).join('')||'<h3>Start a conversation</h3><p>Add the first two messages to get a score. Use Sender for the suspected scammer and Recipient for the potential target.</p>'
 renderFlags()
 const p=liveScore,low=p<42,high=p>=69
 const a=Math.PI*(1-(p||0)/100),x=120+106*Math.cos(a),y=118-106*Math.sin(a)
 $('result').innerHTML='<div class="meter"><svg viewBox="0 0 240 125"><defs><linearGradient id="g"><stop stop-color="#27bb92"/><stop offset=".31" stop-color="#a4d676"/><stop offset=".51" stop-color="#ffce53"/><stop offset=".73" stop-color="#ff9250"/><stop offset="1" stop-color="#f04143"/></linearGradient></defs><path d="M14 118 A106 106 0 0 1 226 118" stroke="'+(liveK?'url(#g)':'var(--line)')+'" stroke-width="15" stroke-linecap="round" fill="none"/>'+(liveK?'<circle cx="'+x+'" cy="'+y+'" r="9" stroke="white" stroke-width="3" fill="#242734"/>':'')+'</svg><div class="value">'+(liveK?p+'<span>%</span>':'—')+'</div></div><span class="badge '+(low?'low':'')+'">'+(!liveK?'Awaiting messages':high?icon('warn',16)+'High risk':low?'Lower risk':'Elevated risk')+'</span><p>'+(liveK?'Compliance risk based on '+(shown===liveK?'the first '+liveK:'all '+shown)+' messages':'First prediction at 2 messages')+'</p>'
 let pts=steps.filter(k=>k<=shown).map((k,i)=>[i*150,78-scores[k]*.78])
 $('plot').innerHTML='<svg height="80" viewBox="0 0 300 80" preserveAspectRatio="none"><defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="#ff664844"/><stop offset="1" stop-color="#ff664803"/></linearGradient></defs><path d="M0 0H300M0 39H300M0 78H300" stroke="var(--line)" stroke-dasharray="4 4"/>'+(pts.length>1?'<polygon fill="url(#fill)" points="0,80 '+pts.join(' ')+' '+pts.at(-1)[0]+',80"/><polyline fill="none" stroke="#f05242" stroke-width="2.5" points="'+pts.join(' ')+'"/>':'')+'</svg>'+steps.map((k,i)=>'<button class="point" style="left:'+i*50+'%" '+(k>shown?'disabled':'')+'><b style="top:'+(pts[i]?.[1]??78)+'px">'+(scores[k]??'–')+(k<=shown?'%':'')+'</b><span>'+k+' messages</span></button>').join('')
 document.querySelectorAll('.point').forEach((b,i)=>b.onclick=()=>{stop();shown=steps[i];stop();render();bottom()})
 $('replay').disabled=!chat.length
 dual();for(let id of ['save','report','scanSigns'])$(id).disabled=!liveK
 updateComplaintBtn()
}
function bottom(){$('messages').scrollTop=$('messages').scrollHeight}
$('replay').onclick=()=>{
 if(timer){stop();render();return}
 if(shown===chat.length)shown=0
 function tick(){if(enabled&&available.includes(shown)&&!lfData)return;shown++;if(shown===chat.length)stop();render();bottom()}
 timer=setInterval(tick,1700);$('replay').innerHTML=icon('pause')+'Pause';tick()
}
$('composer').onsubmit=e=>{e.preventDefault();let t=$('message').value.trim();if(!t)return;load([...chat.slice(0,shown),[$('speaker').selectedIndex,t]]);bottom();$('message').focus()}
$('newChat').onclick=()=>{load([]);$('message').focus()}
function updateComplaintBtn(){
 const lfPct=enabled&&lfData&&!lfData.error?Math.round(lfData.prob*100):0
 $('cyberComplaint').hidden=!(liveK&&(liveScore>50||lfPct>50))
}
$('cyberComplaint').onclick=()=>{
 stop();render()
 const lfPct=enabled&&lfData&&!lfData.error?Math.round(lfData.prob*100):null
 const flags=[...new Set(flagList.map(([l,i])=>l+' (Message '+(i+1)+')')),...aiFlags.map(f=>f.label+' (Message '+f.message+')')]
 const summary=['Cyber Complaint Incident Summary',new Date().toLocaleString(),'',
  'Compliance scores: XGBoost '+liveScore+'%'+(lfPct!==null?' · Longformer '+lfPct+'%':'')+' ('+shown+' messages)',
  'Warning signs: '+(flags.length?flags.join('; '):'None flagged'),'',
  'Transcript:',...chat.slice(0,shown).map(([n,t],i)=>(i+1)+'. '+roles[n]+': '+t)].join('\n')
 modal('File a cyber complaint',
  '<p>Compliance risk is above 50% ('+(lfPct!==null?Math.max(liveScore,lfPct):liveScore)+'%). You can copy or download the incident summary below and report it through an official cybercrime portal.</p>'+
  '<div class="complaint-links"><a class="primary linkBtn" href="https://cybercrime.gov.in/" target="_blank" rel="noopener">India Cyber Crime Portal (1930)</a><a class="border linkBtn" href="https://www.ic3.gov/" target="_blank" rel="noopener">FBI IC3 (US)</a><a class="border linkBtn" href="https://www.actionfraud.police.uk/" target="_blank" rel="noopener">Action Fraud (UK)</a></div>'+
  '<textarea readonly aria-label="Incident summary" style="height:150px"></textarea>'+
  '<div class="row"><button type="button" class="primary" id="copyComplaint">Copy summary</button><button type="button" class="border" id="dlComplaint">Download TXT</button></div><p id="complaintNote"></p>')
 const box=$('content').querySelector('textarea');box.value=summary
 $('copyComplaint').onclick=async()=>{try{await navigator.clipboard.writeText(summary);$('complaintNote').textContent='Copied incident summary to clipboard.'}catch{box.select();document.execCommand('copy');$('complaintNote').textContent='Selected summary text.'}}
 $('dlComplaint').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([summary],{type:'text/plain'}));a.download='cyber-complaint-summary.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
}

const dialog=document.querySelector('dialog')
function modal(title,html){$('title').textContent=title;$('content').innerHTML=html;dialog.showModal()}
$('closeDialog').onclick=()=>dialog.close()
$('info').onclick=$('help').onclick=()=>modal('How it works','<p>Choose a sample and press Replay, or import an English transcript. The sender is the suspected scammer. The recipient is the potential target.</p><p>Two gauges compare a calibrated XGBoost estimate with the raw Longformer class 1 score on the same messages. The two scores may have different calibration. Longformer processes the scored messages on the server.</p><p>Three XGBoost models estimate partial or full compliance using only the first 2, 5 or 10 messages. Select a chart point to review that moment, then resume. Editing or adding a message from a checkpoint replaces later turns.</p><p>Scores below 42% are labeled lower risk, 42–68% elevated and 69% or higher high. These display bands are illustrative. The model assumes a scam context and cannot establish fraud or safety.</p><p>Scans are saved to your account only when you select Save scan. Use anonymized examples. Sample changes and New chat replace the current transcript.</p>')
function editor(edit){
 if(timer){stop();render()}
 modal(edit?'Edit conversation':'Import chat','<p>Enter one message per line. Use Sender: and Recipient: or two distinct names. The first unknown name is treated as the sender. Unlabeled lines alternate.</p>'+(edit?'':'<input type="file" id="upload" accept=".txt,text/plain">')+'<textarea id="lines" aria-label="Transcript" placeholder="Sender: Can we talk?&#10;Recipient: Of course."></textarea><p id="error"></p><button id="apply" class="primary">Analyze conversation</button>')
 if(edit)$('lines').value=chat.slice(0,shown).map(([n,t])=>roles[n]+': '+t).join('\n')
 else $('upload').onchange=async e=>{const f=e.target.files[0];if(!f)return;if(f.size>100000)return $('error').textContent='Choose a file smaller than 100 KB.';$('lines').value=await f.text()}
 $('apply').onclick=()=>{
 let who=[],next=0,arr=$('lines').value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).map(t=>{
 let m=t.match(/^([^:]{1,40}):\s+(.*)$/),n=next
 if(m){let l=m[1].toLowerCase().trim();t=m[2].trim()
 if(['sender','attacker','scammer'].includes(l))n=0
 else if(['recipient','victim','me','you'].includes(l))n=1
 else{if(!who.includes(l))who.push(l);n=who.indexOf(l)}}
 next=1-n;return[n,t]})
 if(who.length>2||!arr.length||arr.length>500||arr.some(([n,t])=>!t||t.length>3000))return $('error').textContent='Use two speakers and 1–500 lines of up to 3,000 characters each.'
 dialog.close();load(arr)
 }
}
$('importChat').onclick=()=>editor(false);$('edit').onclick=()=>editor(true)
async function persist(list){try{const res=await fetch('/history',{method:'POST',headers:{'Content-Type':'application/json','X-SignalGuard':'1'},body:JSON.stringify(list)});if(res.status===401){location.replace('/');return false}if(!res.ok)throw Error();historyList=list;return true}catch{modal('Storage unavailable','<p>Could not save this scan. Check your connection or remove older scans. Export a report instead.</p>');return false}}
$('save').onclick=async()=>{
 let item={name,chat:chat.slice(0,shown),date:new Date().toLocaleString(),score:liveScore}
 if(await persist([item,...historyList]))modal('Scan saved','<p>This conversation is stored in Saved scans in your account. You can reopen or delete it there.</p>')
}
function saved(){
 $('saved').innerHTML='<h1>Saved scans</h1><p>Stored only in your account.</p>'+(historyList.map((o,i)=>'<article><h2>'+esc(o.name||'Custom chat')+' · '+o.score+'%</h2><p>'+esc(o.date)+' · '+o.chat.length+' messages</p><p>'+esc(o.chat[0][1].slice(0,80))+'</p><div class="row"><button class="primary" data-open="'+i+'">Open scan</button><button class="border" data-delete="'+i+'">Delete</button></div></article>').join('')||'<article>No saved scans yet. Choose Save scan in the analyzer to keep a conversation.</article>')
 document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{const o=historyList[b.dataset.open];load(o.chat,o.name);document.querySelector('nav button').click()})
 document.querySelectorAll('[data-delete]').forEach(b=>b.onclick=()=>{modal('Delete this scan?','<p>This removes the saved transcript from your account.</p><button id="remove" class="primary">Delete scan</button>');$('remove').onclick=async()=>{dialog.close();if(await persist(historyList.filter((_,i)=>i!=b.dataset.delete)))saved()}})
}
$('report').onclick=()=>{
 stop();render()
 let text=['SignalGuard | Conversation analysis',enabled && lfData && !lfData.error ? 'Longformer ('+lfData.k+' messages, raw softmax): '+Math.round(lfData.prob*100)+'%' : '',name||'Custom chat',new Date().toLocaleString(),'','Estimated partial or full compliance (TF-IDF + XGBoost)',...Object.entries(scores).map(([k,p])=>k+' messages: '+p+'%'),...(liveK&&shown!==liveK?['Current ('+shown+' messages): '+liveScore+'%']:[]),'','Phrase matches (independent of model)',...new Set(flagList.map(([l,i])=>l+' at message '+(i+1))),'','Transcript',...chat.slice(0,shown).map(([n,t],i)=>(i+1)+'. '+roles[n]+': '+t),'','Only the first 2, 5 and 10 messages are scored. Synthetic COVA-X research model. This is not a fraud probability or a safety guarantee.'].join('\n')
 modal('Export report','<p>The report includes the visible transcript and its checkpoint scores.</p><div class="row"><button class="primary" id="txt">Download TXT</button><button class="primary" id="print">Print / Save PDF</button></div>')
 $('txt').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain'}));a.download='SignalGuard-report.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);dialog.close()}
 $('print').onclick=()=>{dialog.close();window.print()}
}
$('research').innerHTML='<h1>Research</h1><p>Early Risk Prediction in Multi-Turn Scam Conversations Using Partial Dialogue Analysis</p><article><h2>How early can the model predict compliance?</h2><p>ROC-AUC on 1,505 held-out synthetic conversations for the models running here. Higher scores mean better ranking of compliance versus rejection.</p>'+[.7781,.8052,.8622].map((x,i)=>'<div class="bars">'+steps[i]+' turns<div><div style="width:'+100*x+'%"></div></div><b>'+x+'</b></div>').join('')+'</article><article><h2>Paper benchmarks</h2><p>The paper reports 10,985 unique COVA-X conversations across eight categories. Grouped cross-validation reached ROC-AUC of 0.71, 0.80 and 0.85 at the three checkpoints.</p><p>On the held-out split, the paper reports 0.8635 for XGBoost and 0.873 for the full 10-message Longformer.</p></article><article><h2>Limits of the study</h2><p>The data simulates scam conversations. Legitimate conversations were not a comparison group. Predictions estimate whether the recipient may comply within this synthetic setting. Results are exploratory and do not validate real-world fraud detection.</p></article>'
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{
 stop();render();saved()
 document.querySelectorAll('nav button').forEach(btn=>btn.classList.toggle('active',btn===b))
 document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==b.dataset.tab)
})
const quick=document.createElement('span');quick.className='quick';$('count').after(quick)
function sync(){quick.textContent=shown>=2?liveScore+(enabled&&lfData&&!lfData.error?'% / '+Math.round(lfData.prob*100)+'%':'% XGB'):''}
new MutationObserver(sync).observe($('result'),{childList:true});sync()


// Optional live Longformer service. Never substitute a different checkpoint.
const lfURL='/'
let enabled=false,available=[],lfKey='',lfData=null,lfVersion=0,lastStatusCheck=0
const controls=document.createElement('div')
controls.className='lfControls';controls.hidden=true;document.querySelector('.timeline h3').textContent='XGBoost progression'
controls.innerHTML='<button id="connect" class="border">'+icon('layers')+'Compare models</button>'
$('result').after(controls)
function toggleControls(){
 $('connect').innerHTML=icon('layers')+(enabled?'XGBoost only':'Compare models')
 $('connect').disabled=false
}
async function connectModels(manual=false){
 $('connect').disabled=true;$('connect').textContent='Connecting…'
 try{
 const status=await fetch(lfURL+'status',{cache:'no-store',signal:AbortSignal.timeout(7000)}).then(r=>r.json())
 if(status.service!=='SignalGuard')throw Error()
 available=status.available.filter(k=>steps.includes(k))
 controls.hidden=!available.length
 if(!available.length){enabled=false;lfKey='';render();if(manual)setupModels(true);return}
 enabled=true;lfKey='';render()
 }catch{if(manual)setupModels(false)}
 finally{toggleControls()}
}
function setupModels(){
 modal('Longformer unavailable','<p>Longformer is local-only or still loading. XGBoost remains available.</p><button id="retry" class="primary">Retry</button>')
 $('retry').onclick=()=>{dialog.close();connectModels(true)}
}
$('connect').onclick=()=>{
 if(enabled){enabled=false;lfVersion++;lfData=null;lfKey='';toggleControls();render();return}
 connectModels(true)
}
function dual(){
 document.querySelector('.risk h2').lastChild.textContent=enabled?'Model comparison':'Risk assessment'
 if(!enabled)return
 if(available.length<steps.length&&Date.now()-lastStatusCheck>5000){
  lastStatusCheck=Date.now()
  fetch(lfURL+'status',{cache:'no-store',signal:AbortSignal.timeout(5000)}).then(r=>r.json()).then(s=>{
   if(s.service==='SignalGuard'){
    const next=s.available.filter(k=>steps.includes(k))
    if(next.join(',')!==available.join(',')){available=next;lfKey='';render()}
   }
  }).catch(()=>{})
 }
 let k=liveK,lfK=k?(available.includes(k)?k:(available.find(x=>x>=k)||available.at(-1)||0)):0,rows=chat.slice(0,shown),key=lfK+':'+JSON.stringify(rows)
 const box=$('result'),meter=box.querySelector('.meter')
 if(!meter)return
 const pending=Boolean(lfK)
 if(key!==lfKey){
 lfKey=key;lfData=null
 const v=++lfVersion
 if(pending)fetch(lfURL+'predict',{method:'POST',headers:{'Content-Type':'application/json','X-SignalGuard':'1'},body:JSON.stringify({k:lfK,rows}),signal:AbortSignal.timeout(120000)}).then(r=>r.json()).then(d=>{
 if(v!==lfVersion)return
 lfData=d.k===lfK&&Number.isFinite(d.prob)&&d.prob>=0&&d.prob<=1?d:{error:true}
 updateLF()
 }).catch(()=>{if(v===lfVersion){lfData={error:true};updateLF()}})
 }
 box.innerHTML='<div class="dual"><div><h3>XGBoost</h3>'+meter.outerHTML+(xgbMs?'<small>'+xgbMs+' ms</small>':'')+'</div><div><h3>Longformer</h3><div id="lfMeter"></div></div></div><p id="gap"></p><p>'+(k?(shown===k?'First '+k:'All '+shown)+' messages · Estimated compliance':'Add at least 2 messages')+'</p>'
 updateLF()
 function updateLF(){
 if(!$('lfMeter')||!enabled||lfKey!==key)return
 const ok=lfData&&!lfData.error
 const p=ok?Math.round(lfData.prob*100):0
 if(ok)quick.textContent=liveScore+'% / '+p+'%';const angle=(1-p/100)*Math.PI
 const msg=!k?'Waiting':!pending?'No checkpoint':!lfData?'Computing…':!ok?'Retry':lfData.ms+' ms'
 $('lfMeter').innerHTML='<div class="meter"><svg viewBox="0 0 240 125"><path d="M14 118 A106 106 0 0 1 226 118" stroke="'+(ok?'url(#g)':'var(--line)')+'" stroke-width="15" stroke-linecap="round" fill="none"/>'+(ok?'<circle cx="'+(120+106*Math.cos(angle))+'" cy="'+(118-106*Math.sin(angle))+'" r="9" stroke="white" stroke-width="3" fill="#242734"/>':'')+'</svg><div class="value">'+(ok?p+'<span>%</span>':'—')+'</div></div>'+(msg==='Retry'||msg==='No checkpoint'?'<button id="lfRetry">'+msg+' · Check</button>':msg?'<small>'+msg+'</small>':'')
 if($('lfRetry'))$('lfRetry').onclick=connectModels
 $('gap').textContent=ok?'Difference of '+Math.abs(p-liveScore)+' percentage points':available.length?'Available checkpoints · '+available.join(', ')+' messages':'No Longformer weights loaded'
 updateComplaintBtn()
 }
}
sample(Object.keys(samples)[0]);connectModels()




const paper=document.createElement('article')
paper.innerHTML='<h2>'+icon('bookmark')+'Complete research paper</h2><p>8 pages · Author details removed for privacy</p><div class="paperTools"><button class="primary" id="readPaper" aria-expanded="false">Read paper</button><a class="border linkBtn" href="/research.pdf" target="_blank" rel="noopener">Open PDF</a><a class="border linkBtn" download="Early_Risk_Prediction_IEEE_Corrected.pdf" href="/research.pdf">Download PDF</a></div><div id="reader" hidden><div class="paperTools"><button class="border" id="previous">Previous</button><select aria-label="Page" id="pageNum">'+Array.from({length:8},(_,i)=>'<option value="'+(i+1)+'">Page '+(i+1)+' of 8</option>').join('')+'</select><button class="border" id="nextPage">Next</button><button id="smaller" aria-label="Zoom out">−</button><span id="zoom"></span><button id="bigger" aria-label="Zoom in">+</button></div><div class="paperView" tabindex="0"><img id="pageImage"></div></div>'
$('research').querySelector('article').before(paper)
let pageNo=1,magnification=100
function showPage(){
 $('pageNum').value=pageNo;$('previous').disabled=pageNo===1;$('nextPage').disabled=pageNo===8
 $('pageImage').src='/paper-'+pageNo+'.jpg';$('pageImage').alt='Research paper page '+pageNo+' of 8'
 $('pageImage').style.width=magnification+'%';$('pageImage').style.maxWidth=magnification*9+'px'
 $('zoom').textContent=magnification+'%';$('smaller').disabled=magnification===100;$('bigger').disabled=magnification===300
 $('pageImage').parentElement.scrollTo(0,0)
}
$('previous').onclick=()=>{pageNo--;showPage()};$('nextPage').onclick=()=>{pageNo++;showPage()}
$('pageNum').onchange=e=>{pageNo=Number(e.target.value);showPage()}
$('bigger').onclick=()=>{magnification+=25;showPage()};$('smaller').onclick=()=>{magnification-=25;showPage()}
$('readPaper').onclick=()=>{let open=$('reader').hidden;$('reader').hidden=!open;$('readPaper').textContent=open?'Close reader':'Read paper';$('readPaper').setAttribute('aria-expanded',String(open));if(open){showPage();paper.scrollIntoView({block:'start'})}}
const refsTitle=document.createElement('h2')
refsTitle.textContent='References'
refsTitle.style.marginTop='30px'
$('research').appendChild(refsTitle)
for(const ref of [
 {id:'cova',title:'COVA pilot dataset paper',sub:'C. Lochstampfor & A. Roy · A Synthetic Conversational Smishing Dataset for Social Engineering Detection (arXiv:2604.11752)',arxiv:'2604.11752',file:'COVA_arXiv_2604.11752.pdf'},
 {id:'covax',title:'COVA-X dataset paper',sub:'C. Lochstampfor & A. Roy · An Expanded Synthetic Conversation Dataset for Multi-Turn Smishing Detection (arXiv:2606.06879)',arxiv:'2606.06879',file:'COVA-X_arXiv_2606.06879.pdf'}
]){
 const card=document.createElement('article')
 card.innerHTML='<h2>'+icon('bookmark')+ref.title+'</h2><p>'+ref.sub+'</p><div class="paperTools"><button type="button" class="primary" aria-expanded="false">Read paper</button><a class="border linkBtn" href="/ref-paper/'+ref.id+'" target="_blank" rel="noopener">Open PDF</a><a class="border linkBtn" download="'+ref.file+'" href="/ref-paper/'+ref.id+'?download=1">Download PDF</a><a class="border linkBtn" href="https://arxiv.org/abs/'+ref.arxiv+'" target="_blank" rel="noopener">arXiv</a></div><div class="paperView refPdf" hidden><iframe title="'+ref.title+'"></iframe></div>'
 const btn=card.querySelector('button'),box=card.querySelector('.refPdf'),frame=card.querySelector('iframe')
 btn.onclick=()=>{
  const open=box.hidden
  box.hidden=!open
  btn.textContent=open?'Close reader':'Read paper'
  btn.setAttribute('aria-expanded',String(open))
  if(open){if(!frame.src)frame.src='/ref-paper/'+ref.id;card.scrollIntoView({block:'start'})}
 }
 $('research').appendChild(card)
}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
$('logout').onclick=async()=>{
 try{const r=await fetch('/logout',{method:'POST',headers:{'X-SignalGuard':'1','Content-Type':'application/json'},body:'{}'});if(!r.ok)throw Error()
 try{localStorage.setItem('sg-logout',String(Date.now()))}catch{}location.replace('/')}
 catch{modal('Sign out failed','<p>Check your connection and try again.</p>')}
}
{
 window.addEventListener('storage',e=>{if(e.key==='sg-logout')location.reload()})
 fetch('/history').then(r=>r.ok?r.json():Promise.reject()).then(data=>{historyList=data.scans;$('logout').title='Sign out of '+data.user;if(!$('saved').hidden)saved()}).catch(()=>location.replace('/'))
 setInterval(()=>fetch('/session').then(r=>{if(r.status===401)location.replace('/')}).catch(()=>{}),60000)
}
document.querySelectorAll('.side-tabs button').forEach(b=>b.onclick=()=>{
 const target=b.dataset.side
 document.querySelectorAll('.side-tabs button').forEach(btn=>{
  const on=btn===b
  btn.classList.toggle('active',on)
  btn.setAttribute('aria-selected',String(on))
 })
 $('dashboardPane').hidden=target!=='dashboard'
 $('chatbotPane').hidden=target!=='chatbot'
})
async function checkGenAI(){
 try{
  const s=await fetch('/genai/status',{cache:'no-store'}).then(r=>r.json())
  $('aiStatus').textContent=s.configured?(s.model||'Gemini')+' · Ready':'API key needed'
  $('aiKeyBox').hidden=Boolean(s.configured)
 }catch{$('aiStatus').textContent='Unavailable'}
}
function addAIMsg(role,text){
 const el=document.createElement('div')
 el.className='ai-msg '+role
 el.textContent=text
 $('aiLog').appendChild(el)
 $('aiLog').scrollTop=$('aiLog').scrollHeight
 return el
}
async function askGenAI(question,suppliedKey=''){
 if(aiBusy)return
 const q=question.trim()
 if(!q&&!suppliedKey)return
 aiBusy=true;$('aiSend').disabled=true;$('aiKeySave').disabled=true
 if(q){addAIMsg('user',q);aiHistory.push({role:'user',text:q});$('aiInput').value=''}
 const waitEl=addAIMsg('bot','Analyzing with Gemini…')
 try{
  const lfPct=enabled&&lfData&&!lfData.error?Math.round(lfData.prob*100):null
  const existing=[...new Set(flagList.map(([l,i])=>l+' (Message '+(i+1)+')')),...aiFlags.map(f=>f.label+' (Message '+f.message+')')]
  const res=await fetch('/chat',{
   method:'POST',
   headers:{'Content-Type':'application/json','X-SignalGuard':'1'},
   body:JSON.stringify({
    question:q||'Explain why the models show this behavior on the current conversation.',
    api_key:suppliedKey||undefined,
    history:aiHistory.slice(-8),
    context:{chat:chat.slice(0,shown),xgb_score:liveScore??null,lf_score:lfPct,checkpoint:liveK,flags:existing}
   })
  })
  const d=await res.json()
  if(!res.ok){
   waitEl.textContent=d.error||'Unable to reach Gemini.'
   if(d.needs_key){$('aiKeyBox').hidden=false;$('aiStatus').textContent='API key needed'}
   return
  }
  waitEl.textContent=d.answer||'No response returned.'
  aiHistory.push({role:'assistant',text:waitEl.textContent})
  $('aiKeyBox').hidden=true;$('aiStatus').textContent=(d.model||'Gemini')+' · Ready'
 }catch{waitEl.textContent='Connection error while contacting Gemini.'}
 finally{aiBusy=false;$('aiSend').disabled=false;$('aiKeySave').disabled=false}
}
$('scanSigns').onclick=async()=>{
 if(shown<2)return
 const btn=$('scanSigns'),prev=btn.innerHTML
 btn.disabled=true;btn.textContent='Scanning…'
 try{
  const existing=[...new Set(flagList.map(([l,i])=>l+' (Message '+(i+1)+')')),...aiFlags.map(f=>f.label+' (Message '+f.message+')')]
  const res=await fetch('/signals',{method:'POST',headers:{'Content-Type':'application/json','X-SignalGuard':'1'},body:JSON.stringify({chat:chat.slice(0,shown),flags:existing})})
  const d=await res.json()
  if(!res.ok){
   if(d.needs_key){document.querySelector('[data-side="chatbot"]').click();$('aiKeyBox').hidden=false;$('aiStatus').textContent='API key needed'}
   return
  }
  if(Array.isArray(d.warning_signs)){
   let added=0
   for(const s of d.warning_signs){
    const dup=aiFlags.some(f=>f.message===s.message&&f.label.toLowerCase()===s.label.toLowerCase())
    if(!dup){aiFlags.push(s);added++}
   }
   if(added)render()
  }
 }finally{btn.innerHTML=prev;btn.disabled=!liveK}
}
$('aiForm').onsubmit=e=>{e.preventDefault();askGenAI($('aiInput').value,$('aiKeyInput').value.trim())}
$('aiKeySave').onclick=()=>{const k=$('aiKeyInput').value.trim();if(!k)return;$('aiKeyInput').value='';askGenAI('Explain why the models show this behavior on the current conversation.',k)}
for(const b of $('aiPrompts').children)b.onclick=()=>askGenAI(b.dataset.q,$('aiKeyInput').value.trim())
checkGenAI()
