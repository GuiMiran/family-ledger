import React, { useEffect, useState } from 'react';
import type {Api} from './mobile';
import {LinkToSend,inviteLink,seen,type Ready} from './access';
type Home = {id:string;name:string;owner:string;devices:number;last_seen_at:string|null;has_access:boolean};
const state=(h:Home)=>!h.has_access?'Sin acceso. Crea un enlace nuevo para volver a entrar.':h.last_seen_at?`Última vez: ${seen(h.last_seen_at)}`:'Todavía no ha entrado';
const signupLink=(secret:string)=>`${window.location.origin}/#casa=${secret}`;
const day=(value:string)=>new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long'}).format(new Date(value));

export function Homes({api}:{api:Api}){
 const [homes,setHomes]=useState<Home[]|null>(null);
 const [beta,setBeta]=useState<{active:boolean;expires_at:string|null}|null>(null);
 const [ready,setReady]=useState<Ready|null>(null);
 const [asking,setAsking]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [notice,setNotice]=useState('');
 async function load(){const [list,link]=await Promise.all([api('access/homes'),api('access/signup-link')]);setHomes(list.homes);setBeta(link);}
 useEffect(()=>{load().catch(e=>setError(e.message));},[]);
 async function run(action:()=>Promise<void>){
  setBusy(true);setError('');setNotice('');
  try{await action();}catch(e){setError(e instanceof Error?e.message:'No se ha podido completar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 const share=()=>run(async()=>{
  const link=signupLink((await api('access/signup-link','POST')).invitation);
  setReady({id:'beta',name:'Enlace de la beta',link,text:`Prueba Family Ledger, la app para llevar la compra de casa. Toca el enlace y crea tu casa: no hace falta contraseña.\n${link}`});
  setAsking('');await load();
 });
 const stop=()=>run(async()=>{await api('access/signup-link','DELETE');setAsking('');if(ready?.id==='beta')setReady(null);setNotice('El enlace de la beta está apagado. Las casas ya creadas siguen igual.');await load();});
 const renew=(h:Home)=>run(async()=>{
  const link=inviteLink((await api(`access/homes/${h.id}/link`,'POST')).invitation);
  setReady({id:h.id,name:`Enlace de «${h.name}»`,link,text:`Este es tu nuevo enlace personal para entrar en «${h.name}», en Family Ledger. Es solo para ti, no lo reenvíes.\n${link}`});
  setAsking('');await load();
 });
 const close=(h:Home)=>run(async()=>{await api('access/homes/'+h.id,'DELETE');setAsking('');if(ready?.id===h.id)setReady(null);setNotice(`Nadie de «${h.name}» puede entrar. Sus datos se conservan.`);await load();});
 return <section className="panel access-panel" aria-label="Beta">
  <h2>Beta: casas de otras familias</h2>
  <p>Un solo enlace para todos los que la prueben. Al abrirlo, cada uno crea su propia casa. Tú no ves sus compras ni ellos las tuyas.</p>
  {beta&&(beta.active?<><p><strong>Enlace activo hasta el {day(beta.expires_at!)}.</strong></p>
   {asking==='beta'?<div className="access-confirm"><p>El enlace que ya enviaste dejará de crear casas. Las casas creadas siguen igual.</p><button type="button" className="primary" disabled={busy} onClick={()=>void share()}>Sí, cambiar el enlace</button><button type="button" className="secondary" onClick={()=>setAsking('')}>Cancelar</button></div>
   :<div className="access-actions"><button type="button" className="secondary" disabled={busy} onClick={()=>setAsking('beta')}>Cambiar enlace</button><button type="button" className="secondary" disabled={busy} onClick={()=>void stop()}>Apagar enlace</button></div>}</>
   :<button type="button" className="primary" disabled={busy} onClick={()=>void share()}>Crear enlace de la beta</button>)}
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
