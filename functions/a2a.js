import {SITE,CORS,json,load,bumpTool} from './_lib.js';
import {call,Bad,TOOL_NAMES} from './mcp.js';
import {route} from './_ask.js';
import {words} from './_history.js';
// The Dial-A-Dead agent for A2A (Agent2Agent): another agent writes in plain words, this one answers with text,
// data and links. https://a2a-protocol.org  Card: /.well-known/agent-card.json (build_agents.py).
// Speaks 1.0 (SendMessage) and 0.3 (message/send). Every answer is ready at once, so it is always a message, never
// a task: nothing is stored, and task lookups truthfully say "not found".
const HELP=`I find and play Grateful Dead concerts, 1965-1995, and answer questions about the band. I match requests by pattern, not with a language model, so one clear request at a time works best. For example:
- Play Cornell '77
- Every Dark Star at Winterland
- Any Wall of Sound shows in Boston?
- Setlist for August 27, 1972
- Longest Playing in the Band
- What connects Pigpen and the Fillmore East?
- Nights like 5/8/77
- A long Jerry night with a big comeback
- Which two shows were most alike?
- How did the Wall of Sound work?
Or send a data part to choose the lookup yourself: {"tool":"find_show","arguments":{"query":"Red Rocks 1978"}}. Tools and their arguments: ${SITE}/mcp (MCP tools/list).`;
class Rpc extends Error{constructor(code,msg,reason){super(msg);this.code=code;this.reason=reason;}}
const no=()=>new Rpc(-32004,'This operation is not supported','UNSUPPORTED_OPERATION'), gone=()=>new Rpc(-32001,'Task not found: this agent answers with a message and keeps no tasks','TASK_NOT_FOUND');
const isObj=x=>x&&typeof x==='object'&&!Array.isArray(x);

// "How do I order a pizza?" shares a word with the ticket hotline. An article counts if its title is named, or it covers most of the question.
const fits=(r,q)=>{
  const s=r.structuredContent, w=words(q).filter(x=>x.length>2), a=s.articles[0]; if(s.song) return true; if(!a) return false; if(!w.length) return true;
  const n=t=>w.filter(x=>new RegExp('\\b'+x,'i').test(t)).length; return n(a.title)>0||n(a.text)/w.length>.6;
};
export async function answer(parts,ctx,via='a2a'){
  const d=await load(ctx.env,ctx.request.url), run=(t,a)=>{used=t;return call(t,a,ctx);}; let used='', failed=0, r=null;
  const asked=parts.map(p=>isObj(p)&&(isObj(p.data)?p.data:null)).find(Boolean), text=parts.map(p=>isObj(p)&&typeof p.text==='string'?p.text:'').join(' ').trim();
  if(!asked&&!text) throw new Rpc(-32005,'Send a text part or a data part','CONTENT_TYPE_NOT_SUPPORTED');
  try{
    if(asked&&asked.tool!==undefined){
      if(!TOOL_NAMES.includes(asked.tool)) throw new Bad(`No lookup by that name. There are: ${TOOL_NAMES.join(', ')}.`);
      r=await run(asked.tool,isObj(asked.arguments)?asked.arguments:{});
    }else{
      const go=text?route(text,d):null;
      if(go&&go[0]==='guess'){
        r=go[1].query?await run('find_show',{query:go[1].query}):null;
        if(!r||!r.structuredContent.total){r=await run('dead_history',{query:go[1].said});if(!fits(r,go[1].said)) r=null;}
      }else if(go){
        r=await run(...go);
        if(go[0]==='dead_history'&&!fits(r,go[1].query)) r=null;
      }
    }
  }catch(e){if(!(e instanceof Bad)) throw e;failed=1;r={content:[{text:e.message}]};}
  if(used&&ctx.env.DB) ctx.waitUntil(bumpTool(ctx.env,via+':'+used,failed||!r).catch(e=>console.error('tally',e&&e.message)));
  return r?{text:r.content[0].text,data:r.structuredContent,tool:used,failed}:{text:HELP};
}
// null when the caller names formats and none is one of ours
function formats(want){
  if(!Array.isArray(want)||!want.length) return {text:true,data:true};
  const ok=t=>want.some(w=>[t,'*/*',t.split('/')[0]+'/*'].includes(String(w).toLowerCase().split(';')[0].trim()));
  const f={text:ok('text/plain')||ok('text/markdown'),data:ok('application/json')}; return f.text||f.data?f:null;
}
async function send(p,ctx,old){
  const m=isObj(p)&&p.message;
  if(!isObj(m)||!Array.isArray(m.parts)||!m.parts.length||typeof m.messageId!=='string'||!m.messageId) throw new Rpc(-32602,'params.message needs a messageId and at least one part');
  if(m.taskId) throw gone();
  const c=isObj(p.configuration)?p.configuration:{};
  if(c.taskPushNotificationConfig||c.pushNotificationConfig) throw new Rpc(-32003,'Push notifications are not supported','PUSH_NOTIFICATION_NOT_SUPPORTED');
  const f=formats(c.acceptedOutputModes); if(!f) throw new Rpc(-32005,'This agent answers in text/plain and application/json','CONTENT_TYPE_NOT_SUPPORTED');
  const a=await answer(m.parts,ctx), parts=[];
  if(f.text||!a.data) parts.push(old?{kind:'text',text:a.text}:{text:a.text,mediaType:'text/plain'});
  if(f.data&&a.data) parts.push(old?{kind:'data',data:a.data}:{data:a.data,mediaType:'application/json'});
  const msg={messageId:crypto.randomUUID(),contextId:typeof m.contextId==='string'&&m.contextId?m.contextId.slice(0,200):crypto.randomUUID(),role:old?'agent':'ROLE_AGENT',parts,...(a.tool?{metadata:{lookup:a.tool}}:{})};
  return old?{kind:'message',...msg}:{message:msg};
}
const METHODS={
  SendMessage:(p,c)=>send(p,c,false),'message/send':(p,c)=>send(p,c,true),
  GetTask:()=>{throw gone();},'tasks/get':()=>{throw gone();},CancelTask:()=>{throw gone();},'tasks/cancel':()=>{throw gone();},
  ListTasks:p=>({tasks:[],nextPageToken:'',pageSize:Math.min(100,Math.max(1,parseInt(isObj(p)&&p.pageSize,10)||50)),totalSize:0})};
for(const n of ['SendStreamingMessage','message/stream','SubscribeToTask','tasks/resubscribe','GetExtendedAgentCard','agent/getAuthenticatedExtendedCard']) METHODS[n]=()=>{throw no();};
for(const n of ['Create','Get','List','Delete']) METHODS[`${n}TaskPushNotificationConfig${n==='List'?'s':''}`]=METHODS[`tasks/pushNotificationConfig/${n==='Create'?'set':n.toLowerCase()}`]=()=>{throw new Rpc(-32003,'Push notifications are not supported','PUSH_NOTIFICATION_NOT_SUPPORTED');};

export async function onRequest(ctx){
  const {request}=ctx;
  if(request.method==='OPTIONS') return new Response(null,{status:204,headers:CORS});
  if(request.method==='GET'&&/text\/html/.test(request.headers.get('Accept')||'')) return Response.redirect(new URL('/agents',request.url),302);
  if(request.method!=='POST') return json({error:`This is an A2A agent: POST JSON-RPC here. Card: ${SITE}/.well-known/agent-card.json`},405,{Allow:'POST, OPTIONS'});
  let m=null;
  const fail=(code,message,reason,id=null)=>json({jsonrpc:'2.0',id,error:{code,message,...(reason?{data:[{'@type':'type.googleapis.com/google.rpc.ErrorInfo',reason,domain:'a2a-protocol.org'}]}:{})}});
  try{const t=await request.text();if(t.length>65536) return fail(-32600,'Request is too large');m=JSON.parse(t);}catch(e){return fail(-32700,'Invalid JSON payload');}
  const id=isObj(m)&&(typeof m.id==='string'||typeof m.id==='number')?m.id:null;
  if(!isObj(m)||m.jsonrpc!=='2.0'||typeof m.method!=='string'||id===null) return fail(-32600,'Send one JSON-RPC 2.0 request with an id',null,id);
  const v=(request.headers.get('A2A-Version')||new URL(request.url).searchParams.get('A2A-Version')||'').trim();
  if(v&&!/^(?:1\.0|0\.3)(?:\.\d+)?$/.test(v)) return fail(-32009,'Version not supported. This agent speaks 1.0 and 0.3','VERSION_NOT_SUPPORTED',id);
  if(!Object.hasOwn(METHODS,m.method)) return fail(-32601,'Method not found',null,id);
  try{return json({jsonrpc:'2.0',id,result:await METHODS[m.method](m.params,ctx)});}
  catch(e){
    if(e instanceof Rpc) return fail(e.code,e.message,e.reason,id);
    console.error('a2a',e&&e.stack);return fail(-32603,'Internal error',null,id);
  }
}
