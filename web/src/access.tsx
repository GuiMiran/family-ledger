import React, { useEffect, useState } from 'react';
import {Icon,type Api} from './mobile';
export type Member = {name:string;admin:boolean;operator?:boolean};
type Person = {id:string;name:string;admin:boolean;devices:number;last_seen_at:string|null};
export type Ready = {id:string;name:string;text:string;link:string};
export const seen=(value:string)=>new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'}).format(new Date(value));
const state=(p:Person)=>!p.last_seen_at?'Todavía no ha entrado':`Última vez: ${seen(p.last_seen_at)}`+(p.devices>1?` · ${p.devices} dispositivos`:p.devices?'':' · ningún dispositivo dentro');

export const inviteLink=(secret:string)=>`${window.location.origin}/#invite=${secret}`;
// The link is shown once, right after creating it.
export function LinkToSend({ready,own=false}:{ready:Ready;own?:boolean}){
 const [message,setMessage]=useState('');
 async function share(){
  setMessage('');
  try{await navigator.share({text:ready.text});}
  catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setMessage('No se ha podido enviar. Usa «Copiar mensaje».');}
 }
 async function copy(){
  try{await navigator.clipboard.writeText(ready.text);setMessage(own?'Enlace copiado. Pégalo en un sitio donde lo encuentres, como tus notas.':'Mensaje copiado. Pégalo en WhatsApp.');}
  catch{setMessage('No se ha podido copiar. Mantén pulsado el enlace para copiarlo.');}
 }
 return <div className="access-ready"><h3>{own?'Tu enlace personal':ready.name}</h3><p>{own?'Es solo tuyo: quien lo tenga entra en tu casa. No se vuelve a mostrar, pero puedes crear otro desde tu perfil.':'Envíalo ahora: por seguridad no se vuelve a mostrar. Si se pierde, crea otro.'}</p><p className="access-link">{ready.link}</p>
  {'share' in navigator&&<button type="button" className="primary" onClick={()=>void share()}>{own?'Guardar mi enlace':'Enviar enlace'}</button>}
  <button type="button" className={'share' in navigator?'secondary':'primary'} onClick={()=>void copy()}>{own?'Copiar mi enlace':'Copiar mensaje'}</button>
  {message&&<p role="status">{message}</p>}</div>;
}

export function Access({member,api,onLeave}:{member:Member;api:Api;onLeave:()=>void}){
 const [people,setPeople]=useState<Person[]|null>(null);
 const [name,setName]=useState('');
 const [ready,setReady]=useState<Ready|null>(null);
 const [asking,setAsking]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [notice,setNotice]=useState('');
 async function load(){const result=await api('access/members');setPeople(result.members);}
 useEffect(()=>{if(member.admin)load().catch(e=>setError(e.message));},[]);
 async function run(action:()=>Promise<void>){
  setBusy(true);setError('');setNotice('');
  try{await action();}catch(e){setError(e instanceof Error?e.message:'No se ha podido completar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 function show(result:{member:Person;invitation:string}){
  const link=inviteLink(result.invitation);
  setReady({id:result.member.id,name:`Enlace de ${result.member.name}`,link,text:`Hola, ${result.member.name}. Este es tu enlace para entrar en Family Ledger, la app de nuestra casa. Tócalo y ya estás dentro. Es solo para ti, no lo reenvíes:\n${link}`});
  setAsking('');
 }
 const invite=()=>run(async()=>{show(await api('access/members','POST',{name:name.trim()}));setName('');await load();});
 const renew=(p:Person)=>run(async()=>{show(await api(`access/members/${p.id}/link`,'POST'));await load();});
 const remove=(p:Person)=>run(async()=>{await api('access/members/'+p.id,'DELETE');setAsking('');if(ready?.id===p.id)setReady(null);setNotice(`${p.name} ya no puede entrar.`);await load();});
 const ownLink=()=>run(async()=>{const link=inviteLink((await api('access/home/link','POST')).invitation);setReady({id:'own',name:member.name,link,text:ownLinkText(link)});});
 const leave=()=>run(async()=>{await api('access/logout','POST');onLeave();});
 return <section className="panel access-panel">
  {member.admin?<>
   <h2>Quién puede entrar en tu casa</h2>
   <p>Invita aquí solo a quien comparte tu casa: verá todos vuestros tickets y gastos.{member.operator?' Para que otra familia cree la suya, usa «Beta», más abajo.':''}</p>
   <form className="access-invite" onSubmit={e=>{e.preventDefault();if(name.trim())void invite();}}>
    <label className="field">Nombre de la persona<input maxLength={60} value={name} disabled={busy} placeholder="Ej.: Mamá" autoComplete="off" onChange={e=>setName(e.target.value)}/></label>
    <button className="primary" disabled={busy||!name.trim()}>Crear su enlace</button>
   </form>
   {error&&<div className="alert" role="alert">{error}</div>}{notice&&<div className="notice" role="status">{notice}</div>}
   {ready&&<LinkToSend key={ready.link} ready={ready} own={ready.id==='own'}/>}
   {people&&<ul className="access-people">{people.map(p=><li key={p.id}>
    <div><strong>{p.admin?'Tú':p.name}</strong><span>{p.admin?'Administras esta casa':state(p)}</span></div>
    {!p.admin&&(asking===p.id?<div className="access-confirm"><p>Dejará de entrar en todos sus dispositivos.</p><button type="button" className="danger" disabled={busy} onClick={()=>void remove(p)}>Sí, quitar a {p.name}</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
    :asking==='new:'+p.id?<div className="access-confirm"><p>Su enlace actual dejará de funcionar y tendrá que abrir el nuevo.</p><button type="button" className="primary" disabled={busy} onClick={()=>void renew(p)}>Sí, crear otro enlace</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
    :<div className="access-actions"><button type="button" className="secondary" disabled={busy} aria-label={'Nuevo enlace para '+p.name} onClick={()=>setAsking('new:'+p.id)}>Nuevo enlace</button><button type="button" className="secondary" disabled={busy} aria-label={'Quitar acceso a '+p.name} onClick={()=>setAsking(p.id)}>Quitar</button></div>)}
   </li>)}</ul>}
   {!member.operator&&<div className="access-own"><p>¿Quieres entrar desde otro móvil? Crea otro enlace personal. El que guardaste antes dejará de servir; aquí sigues dentro.</p><button type="button" className="secondary" disabled={busy} onClick={()=>void ownLink()}>Crear mi enlace personal</button></div>}
  </>:<><h2>Hola, {member.name}</h2><p>Para volver a entrar, toca el enlace que te enviaron. Es solo tuyo: no lo reenvíes.</p>{error&&<div className="alert" role="alert">{error}</div>}</>}
  {asking==='leave'?<div className="access-confirm"><p>Para volver tendrás que tocar tu enlace.</p><button type="button" className="danger" disabled={busy} onClick={()=>void leave()}>Sí, salir</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
  :<button type="button" className="text-action access-leave" onClick={()=>setAsking('leave')}>Salir en este dispositivo</button>}
 </section>;
}

const ownLinkText=(link:string)=>`Mi enlace para entrar en Family Ledger. Es solo mío: no lo reenvío.\n${link}`;

// The first thing a new person sees: two questions and they are in their own home.
export function CreateHome({secret,onDone}:{secret:string;onDone:(member:Member)=>void}){
 const [name,setName]=useState('');
 const [home,setHome]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [done,setDone]=useState<{member:Member;link:string}|null>(null);
 async function save(){
  setBusy(true);setError('');
  try{
   const response=await fetch('/api/v1/access/signup',{method:'POST',headers:{'Content-Type':'application/json','X-Family-Ledger':'app'},body:JSON.stringify({invitation:secret,name:name.trim(),home:home.trim()}),cache:'no-store',credentials:'same-origin'});
   if(response.status===201){const result=await response.json();setDone({member:result.member,link:inviteLink(result.invitation)});return;}
   setError(response.status===401?'Este enlace ya no sirve para crear casas. Pide otro a quien te lo envió.':response.status===409?'No se ha podido crear la casa: la beta está completa o ya tienes una en este móvil. Cierra la app y vuelve a tocar el enlace.':response.status===422?'Revisa los dos nombres.':response.status===429?'Espera un minuto y vuelve a intentarlo.':'No se ha podido crear. Puedes reintentar.');
  }catch{setError('No hay conexión. Tus respuestas siguen aquí: vuelve a intentarlo.');}
  finally{setBusy(false);}
 }
 if(done)return <main className="welcome"><div className="brand-mark">f<span>·</span></div><span className="eyebrow">FAMILY LEDGER</span><h1>Tu casa está lista</h1>
  <div className="welcome-form access-panel"><p>Guarda tu enlace personal. Lo necesitarás para entrar desde otro móvil o si este te pide entrar otra vez.</p>
   <LinkToSend ready={{id:'own',name:done.member.name,link:done.link,text:ownLinkText(done.link)}} own/>
   <button className="primary" onClick={()=>onDone(done.member)}>Entrar en mi casa</button></div></main>;
 return <main className="welcome"><div className="brand-mark">f<span>·</span></div><span className="eyebrow">FAMILY LEDGER</span><h1>Crea tu casa</h1>
  <form className="welcome-form" onSubmit={e=>{e.preventDefault();if(name.trim()&&home.trim())void save();}}>
   <p>Para llevar la compra de casa. Empieza vacía y solo la verán las personas que tú invites.</p>
   <label className="field">¿Cómo te llamas?<input maxLength={60} value={name} disabled={busy} autoComplete="given-name" onChange={e=>setName(e.target.value)}/></label>
   <label className="field">¿Cómo se llama tu casa?<input maxLength={60} value={home} disabled={busy} placeholder="Ej.: Nuestra casa" autoComplete="off" onChange={e=>setHome(e.target.value)}/></label>
   {error&&<div className="alert" role="alert">{error}</div>}
   <button className="primary" disabled={busy||!name.trim()||!home.trim()}>Crear mi casa</button>
   <p>¿Ya tienes casa? Toca tu enlace personal, el que guardaste al crearla.</p>
  </form></main>;
}

export function Welcome({title,message,onRetry}:{title?:string;message:string;onRetry?:()=>void}){
 return <main className="welcome"><div className="brand-mark">f<span>·</span></div><span className="eyebrow">FAMILY LEDGER</span><h1>{onRetry?'No hay conexión':title||(message?'No has podido entrar':'Toca tu enlace para entrar')}</h1><div className="welcome-note"><Icon name="user"/><div><strong>{message||'Búscalo en el mensaje que te enviaron por WhatsApp.'}</strong>{(onRetry||!message)&&<p>{onRetry?'Comprueba tu conexión y vuelve a intentarlo.':'¿No lo encuentras? Pide otro a quien te invitó. No hace falta contraseña.'}</p>}</div></div>{onRetry&&<button className="primary" onClick={onRetry}>Reintentar</button>}</main>;
}
