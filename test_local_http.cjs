// Actual HTTP, independent JavaScript runtimes, no BroadcastChannel/fetch APIs.
const {setup}=require('./test_widget.cjs');
const assert=require('node:assert/strict');
const http=require('node:http');const {spawn}=require('node:child_process');const readline=require('node:readline');
(async()=>{
const server=spawn(process.env.PHASMO_TEST_PYTHON || 'python3',['-u','test_server_fixture.py'],{cwd:__dirname});
server.stderr.pipe(process.stderr);const lines=readline.createInterface({input:server.stdout});
const nextLine=()=>new Promise(resolve=>lines.once('line',resolve));
const port=await nextLine();const base='http://127.0.0.1:'+port;
function request(path, method='GET', body, headers={}){return new Promise((resolve,reject)=>{
 const data=body===undefined?undefined:JSON.stringify(body);const r=http.request(base+path,{method,headers:{...headers,...(data?{'Content-Length':Buffer.byteLength(data)}:{})}},resp=>{
 let text='';resp.on('data',s=>text+=s);resp.on('end',()=>resolve({status:resp.statusCode,text}));});r.on('error',reject);if(data)r.write(data);r.end();
});}
let pending=[];
function XHR(){this.open=(method,path)=>{this.method=method;this.path=path};this.send=()=>{
 const complete=request(this.path).then(r=>{this.status=r.status;this.responseText=r.text;this.onload()});pending.push(complete);
};}
async function poll(runtime){runtime.context.pollLocal();await Promise.all(pending.splice(0));}
async function publish(evidence,session=1){const response=nextLine();server.stdin.write(JSON.stringify({session_key:[session],evidence,difficulty:"Nightmare"})+'\n');await response;}
try{
 const keys=['emf-5','uv-handprint','writing','freezing','dots','orbs','spirit-box'];
 const marks=Object.fromEntries(keys.map(k=>[k,k==='emf-5'?'found':'default']));await publish(marks);
 const obs=setup('local_widget.js',{XMLHttpRequest:XHR,fetch:undefined,AbortController:undefined,BroadcastChannel:undefined});
 const second=setup('local_widget.js',{XMLHttpRequest:XHR,fetch:undefined,AbortController:undefined,BroadcastChannel:undefined});
 await Promise.all(pending.splice(0));
 assert.equal(obs.evidence('emf-5').dataset.state,'found');assert.match(obs.subtitle.textContent,/JOURNAL LIVE/);assert.equal(obs.difficulty.textContent,'Nightmare');
 const html=(await request('/controls')).text;const token=html.match(/const token='([^']+)'/)[1];
 async function command(command){const r=await request('/command','POST',{command},{Origin:base,'X-Phasmo-Control':token,'Content-Type':'application/json'});assert.equal(r.status,200);}
 await command('!am');await poll(obs);await poll(second);
 assert.equal(obs.evidence('mist').dataset.state,'found');assert.equal(second.evidence('mist').dataset.state,'found');
 marks['emf-5']='rejected';await publish(marks);await poll(obs);assert.equal(obs.evidence('emf-5').dataset.state,'rejected');assert.equal(obs.evidence('mist').dataset.state,'found');
 await command('!as');await command('!as');await poll(obs);assert.equal(obs.evidence('footprints').dataset.state,'rejected');
 await command('!re');await poll(obs);assert.equal(obs.evidence('mist').dataset.state,'default');assert.equal(obs.evidence('emf-5').dataset.state,'rejected');
 const state=JSON.parse((await request('/state')).text);assert.notEqual(state.overlay_last_seen_seconds,null);
 console.log('PASS local overlay HTTP integration: two independent runtimes, journal updates, shared extra commands, reset, heartbeat; no modern messaging/fetch dependencies.');
}finally{server.stdin.end();lines.close();}
})().catch(e=>{console.error(e);process.exit(1)});
