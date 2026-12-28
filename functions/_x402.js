// x402 (https://docs.x402.org, version 2) for one thing only: an optional tip. Every tool, API and page is free and
// never answers 402. Hand-written, no dependencies. Keep it out of functions/mcp.js: Claude's directory generally
// refuses crypto software and OpenAI's refuses crypto transfers, so a tip tool there would cost us both listings.
// Off until TIP_WALLET (a public 0x address, never a key) is set in the Pages dashboard.
import {SITE,CORS} from './_lib.js';
const USDC={'eip155:8453':['0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913','USD Coin'],   // Base
  'eip155:84532':['0x036CbD53842c5426634e7929541eC2318f3dCF7e','USDC']};                // Base Sepolia, play money for tests
export const AMOUNTS={'0.10':'100000','1':'1000000','5':'5000000'};                     // dollars -> USDC units
const USD=['0.10','1','5'];
export const FREE='Every tool, API, feed and page on dialadead.com is free: no key, account, wallet or payment.';
const FOR='An optional tip toward running the site. It buys nothing, unlocks nothing and is not payment for music.';
const enc=o=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o))));
const dec=s=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0))));
const same=(a,b)=>String(a).toLowerCase()===String(b).toLowerCase();

// null while tips are off, or when a setting is wrong: better closed than sending money somewhere odd.
export function tipConfig(env){
  const payTo=String(env.TIP_WALLET||'').trim(), network=env.TIP_NETWORK||'eip155:8453', facilitator=env.TIP_FACILITATOR||'https://facilitator.payai.network';
  if(!/^0x[0-9a-fA-F]{40}$/.test(payTo)||/^0x0+$/.test(payTo)||!USDC[network]||!/^https?:\/\//.test(facilitator)) return null;
  return {payTo,network,facilitator:facilitator.replace(/\/$/,'')};
}
export const prices=env=>({version:1,resources:tipConfig(env)?[SITE+'/api/tip']:[],instructions:FREE+' The tip is optional.',
  free:[SITE+'/mcp',...['connections','history','charts','usage'].map(x=>`${SITE}/api/${x}`),SITE+'/feed.json',SITE+'/feed.xml',SITE+'/shows.json',SITE+'/songs.json'].map(url=>({url,amount:'0',payment_required:false})),
  tip:{url:SITE+'/api/tip',open:!!tipConfig(env),optional:true,amounts_usd:USD,about:FOR}});

const reply=(o,status=200,h={})=>new Response(JSON.stringify(o),{status,headers:{'Content-Type':'application/json; charset=utf-8',...CORS,
  'Access-Control-Expose-Headers':'PAYMENT-REQUIRED, PAYMENT-RESPONSE','Cache-Control':'no-store',...h}});
async function ask(c,path,body){
  const r=await fetch(c.facilitator+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(25000)});
  const o=await r.json(); if(!o||typeof o!=='object') throw new Error('facilitator '+r.status); return o;
}
export async function tip(request,env){
  const c=tipConfig(env), usd=new URL(request.url).searchParams.get('amount')||'0.10';
  if(!c) return reply({open:false,free:true,message:'Tips are not open yet, and nothing was charged. '+FREE});
  if(!Object.hasOwn(AMOUNTS,usd)) return reply({error:'amount must be 0.10, 1 or 5 (US dollars).'},400);
  const [asset,name]=USDC[c.network];
  const need={scheme:'exact',network:c.network,amount:AMOUNTS[usd],asset,payTo:c.payTo,maxTimeoutSeconds:120,extra:{name,version:'2'}};
  const required=error=>({x402Version:2,error,
    resource:{url:`${SITE}/api/tip?amount=${usd}`,description:`Optional $${usd} tip for Dial-A-Dead, a free Grateful Dead show player. ${FOR}`,mimeType:'application/json',serviceName:'Dial-A-Dead',tags:['music','grateful-dead','tip'],iconUrl:SITE+'/Skull.png'},
    accepts:[need],
    extensions:{bazaar:{info:{input:{type:'http',method:'GET',queryParams:{amount:usd}},output:{type:'json',example:{thanks:true,amount_usd:usd}}},
      schema:{$schema:'https://json-schema.org/draft/2020-12/schema',type:'object',properties:{
        input:{type:'object',properties:{type:{type:'string',const:'http'},method:{type:'string',enum:['GET']},queryParams:{type:'object',properties:{amount:{type:'string',enum:USD}}}},required:['type','method'],additionalProperties:false},
        output:{type:'object',properties:{type:{type:'string'},example:{type:'object'}},required:['type']}},required:['input']}}}});
  const refuse=(error,settled)=>reply({error,optional:true,free:FREE,about:FOR,amounts_usd:USD},402,
    {'PAYMENT-REQUIRED':enc(required(error)),...(settled?{'PAYMENT-RESPONSE':enc(settled)}:{})});

  const sent=request.headers.get('PAYMENT-SIGNATURE');
  if(!sent) return refuse('PAYMENT-SIGNATURE header is required');
  let p; try{if(sent.length>16384) throw 0;p=dec(sent);}catch(e){return refuse('invalid_payload');}
  // Checked here as well as by the facilitator: the terms are ours, never the caller's.
  const a=p&&p.accepted, w=p&&p.payload&&p.payload.authorization;
  if(!a||!w||p.x402Version!==2) return refuse('invalid_payload');
  if(a.scheme!==need.scheme||a.network!==need.network||a.amount!==need.amount||w.value!==need.amount||!same(a.asset,asset)||!same(a.payTo,c.payTo)||!same(w.to,c.payTo)) return refuse('invalid_payment_requirements');
  const body={x402Version:2,paymentPayload:p,paymentRequirements:need};
  try{const v=await ask(c,'/verify',body);if(v.isValid!==true) return refuse(String(v.invalidReason||'invalid_payment').slice(0,100));}
  catch(e){console.error('tip verify',e&&e.message);return reply({error:'The payment service did not answer. Nothing was charged.',free:FREE},503);}
  let s;
  try{s=await ask(c,'/settle',body);}
  catch(e){console.error('tip settle',e&&e.message);        // the money may have moved, so never say it did not
    return reply({error:'The payment service did not confirm the tip, so it may or may not have gone through. Check the wallet before signing another one.',free:FREE},504);}
  const done={success:s.success===true,transaction:String(s.transaction||''),network:c.network,...(s.payer?{payer:String(s.payer)}:{}),...(s.success===true?{}:{errorReason:String(s.errorReason||'unexpected_settle_error').slice(0,100)})};
  if(done.errorReason==='settlement_pending') return reply({pending:true,transaction:done.transaction,message:'The tip was sent and is waiting to be confirmed. Do not send it again.'},202,{'PAYMENT-RESPONSE':enc(done)});
  if(!done.success) return refuse(done.errorReason,done);
  return reply({thanks:true,amount_usd:usd,transaction:done.transaction,message:'Thank you. '+FREE},200,{'PAYMENT-RESPONSE':enc(done)});
}
