import React, { useEffect, useState } from 'react';
import type {Api} from './mobile';
import {LinkToSend,inviteLink,seen,type Ready} from './access';
type Home = {id:string;name:string;owner:string;devices:number;last_seen_at:string|null;has_access:boolean};
const state=(h:Home)=>!h.has_access?'Sin acceso. Crea un enlace nuevo para volver a entrar.':h.last_seen_at?`Última vez: ${seen(h.last_seen_at)}`:'Todavía no ha entrado';

export function Homes({api}:{api:Api}){
 const [homes,setHomes]=useState<Home[]|null>(null);
 const [name,setName]=useState('');
 const [owner,setOwner]=useState('');
 const [ready,setReady]=useState<Ready|null>(null);
 const [asking,setAsking]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [notice,setNotice]=useState('');
 async function load(){setHomes((await api('access/homes')).homes);}
 useEffect(()=>{load().catch(e=>setError(e.message));},[]);
 async function run(action:()=>Promise<void>){
  setBusy(true);setError('');setNotice('');
  try{await action();}catch(e){setError(e instanceof Error?e.message:'No se ha podido completar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 function show(result:{home:Home;invitation:string}){
  const link=inviteLink(result.invitation);
  setReady({id:result.home.id,name:result.home.owner,link,text:`Hola, ${result.home.owner}. Te he creado «${result.home.name}» en Family Ledger, la app para llevar la compra de casa. Está vacía y no se mezcla con la mía. Toca el enlace y ya estás dentro. Es solo para ti, no lo reenvíes: desde la app puedes invitar a los tuyos.\n${link}`});
  setAsking('');
 }
 const create=()=>run(async()=>{show(await api('access/homes','POST',{name:name.trim(),owner:owner.trim()}));setName('');setOwner('');await load();});
 const renew=(h:Home)=>run(async()=>{show(await api(`access/homes/${h.id}/link`,'POST'));await load();});
 const close=(h:Home)=>run(async()=>{await api('access/homes/'+h.id,'DELETE');setAsking('');if(ready?.id===h.id)setReady(null);setNotice(`Nadie de «${h.name}» puede entrar. Sus datos se conservan.`);await load();});
 return <section className="panel access-panel" aria-label="Otras casas">
  <h2>Otras casas</h2>
  <p>Para familiares que viven aparte. Cada casa empieza vacía, y aquí no ves sus compras ni ellos las tuyas.</p>
  <form className="access-invite" onSubmit={e=>{e.preventDefault();if(name.trim()&&owner.trim())void create();}}>
   <label className="field">Nombre de la casa<input maxLength={60} value={name} disabled={busy} placeholder="Ej.: Casa de mis padres" autoComplete="off" onChange={e=>setName(e.target.value)}/></label>
   <label className="field">Quién la lleva<input maxLength={60} value={owner} disabled={busy} placeholder="Ej.: Papá" autoComplete="off" onChange={e=>setOwner(e.target.value)}/></label>
   <button className="primary" disabled={busy||!name.trim()||!owner.trim()}>Crear casa</button>
  </form>
  {error&&<div className="alert" role="alert">{error}</div>}{notice&&<div className="notice" role="status">{notice}</div>}
  {ready&&<LinkToSend key={ready.link} ready={ready}/>}
  {!!homes?.length&&<ul className="access-people">{homes.map(h=><li key={h.id}>
   <div><strong>{h.name}</strong><span>La lleva {h.owner}. {state(h)}</span></div>
   {asking===h.id?<div className="access-confirm"><p>Nadie de esta casa podrá entrar. Sus datos se conservan, pero si le devuelves el acceso tendrá que invitar de nuevo a los suyos.</p><button type="button" className="danger" disabled={busy} onClick={()=>void close(h)}>Sí, quitar el acceso</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
   :asking==='new:'+h.id?<div className="access-confirm"><p>El enlace actual de {h.owner} dejará de funcionar y tendrá que abrir el nuevo.</p><button type="button" className="primary" disabled={busy} onClick={()=>void renew(h)}>Sí, crear otro enlace</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
   :<div className="access-actions"><button type="button" className="secondary" disabled={busy} aria-label={'Nuevo enlace para '+h.name} onClick={()=>h.has_access?setAsking('new:'+h.id):void renew(h)}>Nuevo enlace</button>{h.has_access&&<button type="button" className="secondary" disabled={busy} aria-label={'Quitar acceso a '+h.name} onClick={()=>setAsking(h.id)}>Quitar</button>}</div>}
  </li>)}</ul>}
 </section>;
}
