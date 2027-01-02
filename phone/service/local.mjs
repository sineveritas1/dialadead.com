// The live site's own MCP server, running on the phone machine. Same files as dialadead.com
// (functions/*.js and the JSON beside them), so there is one codebase and nothing to keep in step.
import {readFile,writeFile,mkdir,rename} from 'node:fs/promises';
import {resolve,join,sep} from 'node:path';
import {fileURLToPath} from 'node:url';

export const REPO=resolve(process.env.DAD_REPO||fileURLToPath(new URL('../..',import.meta.url)));
export const DATA=resolve(process.env.DAD_DATA||'/var/lib/dialadead');
export const ORIGIN='http://localhost';                 // only used to resolve our own file names
const META=join(DATA,'meta');

// What Cloudflare calls env.ASSETS: read one of the site's files from disk, never outside the repo.
export const env={ASSETS:{async fetch(u){
  let p=decodeURIComponent(new URL(u).pathname); if(!/\.\w+$/.test(p)) p+='.html';
  const f=resolve(REPO,'.'+p); if(!f.startsWith(REPO+sep)) return new Response('',{status:404});
  try{return new Response(await readFile(f));}catch{return new Response('',{status:404});}
}}};

// Archive.org's description of a tape (its file list) hardly ever changes, so each one is kept on disk.
// A fresh copy is fetched after 30 days; if the Archive is down, the old one is used.
const real=globalThis.fetch, FRESH=30*864e5;
export async function metadata(id,{fresh=FRESH}={}){
  if(!/^[\w.-]+$/.test(id)) throw new Error('bad id');
  const f=join(META,id+'.json'); let old=null;
  try{old=JSON.parse(await readFile(f,'utf8'));}catch{}
  if(old&&Date.now()-old.saved<fresh) return old.meta;
  try{
    const r=await real(`https://archive.org/metadata/${id}`,{signal:AbortSignal.timeout(12000)});
    if(!r.ok) throw new Error('archive.org '+r.status);
    const meta=await r.json(); if(!meta.files?.length) throw new Error('archive.org sent no files');
    await mkdir(META,{recursive:true}); const tmp=`${f}.${process.pid}.${Math.random().toString(36).slice(2)}`;
    await writeFile(tmp,JSON.stringify({saved:Date.now(),meta})); await rename(tmp,f);
    return meta;
  }catch(e){if(old) return old.meta; throw e;}
}
globalThis.fetch=async(u,o)=>{
  const m=String(u?.url||u).match(/^https:\/\/archive\.org\/metadata\/([\w.-]+)$/);
  return m?Response.json(await metadata(m[1])):real(u,o);
};

const mcp=await import(new URL('functions/mcp.js','file://'+REPO+'/'));
const lib=await import(new URL('functions/_lib.js','file://'+REPO+'/'));
export const tracksOf=id=>mcp.tracksOf(id,env,ORIGIN);
export const index=()=>lib.load(env,ORIGIN);
export const norm=lib.norm;
export const shows=async()=>(await lib.load(env,ORIGIN)).shows;
export const serveMcp=request=>mcp.serve({request,env,waitUntil(){}});
