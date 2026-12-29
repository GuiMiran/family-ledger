import React, { useEffect, useState } from 'react';
import type {Api} from './mobile';
type Settings = {available:boolean;enabled:boolean;can_enable:boolean;notice_version:number;used_usd:string;limit_usd:string|null};
// Version of the text below. Raise it with NOTICE_VERSION in app/application/ai_settings.py when the provider or the data change.
const NOTICE=1;
const dollars=(value:string)=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'USD',currencyDisplay:'narrowSymbol'}).format(Number(value));

export function AiPermission({api}:{api:Api}){
 const [settings,setSettings]=useState<Settings|null>(null);
 const [reading,setReading]=useState(false);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 useEffect(()=>{let active=true;api('ai/settings').then(r=>{if(active)setSettings(r);}).catch(()=>{});return()=>{active=false;};},[]);
 // Nothing to decide until the service exists.
 if(!settings?.available||!settings.limit_usd)return null;
 async function change(body:unknown){
  setBusy(true);setError('');
  try{setSettings(await api('ai/settings','PUT',body));setReading(false);}
  catch(e){setError(e instanceof Error?e.message:'No se ha podido guardar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 return <section className="panel access-panel" aria-label="Ayuda de la IA">
  <h2>Ayuda de la IA</h2>
  <p>{settings.enabled?'Activada para toda la familia. Sugiere qué producto es una línea del ticket; tú decides siempre.':'Apagada. No sale ningún dato de vuestra casa.'}</p>
  {error&&<div className="alert" role="alert">{error}</div>}
  {settings.enabled?<><p>Este mes: hasta {dollars(settings.used_usd)} de {dollars(settings.limit_usd)}. Al llegar al límite se detiene sola.</p><button type="button" className="secondary" disabled={busy} onClick={()=>void change({enabled:false})}>Apagar la IA</button></>
  :!settings.can_enable?<p>Solo puede activarla quien administra los accesos.</p>
  :settings.notice_version!==NOTICE?<p>Actualiza la app para leer el aviso antes de activarla.</p>
  :!reading?<button type="button" className="secondary" onClick={()=>setReading(true)}>Leer antes de activar</button>
  :<div className="ai-notice"><h3>Qué ocurre si la activas</h3><ul>
   <li><strong>Qué sale:</strong> los textos de productos que aceptes en cada envío y nombres de productos de vuestro catálogo.</li>
   <li><strong>Qué no sale:</strong> fotos, importes, fechas ni tiendas. Revisa cada texto antes de aceptarlo, por si incluye algún dato personal.</li>
   <li><strong>Quién lo recibe:</strong> Anthropic, la empresa de Claude. No lo conserva de forma habitual, pero puede guardar hasta 2 años lo que marquen sus sistemas de seguridad.</li>
   <li><strong>Límite:</strong> {dollars(settings.limit_usd)} al mes para vuestra casa.</li>
   <li><strong>Apagarla:</strong> cualquiera de la familia puede hacerlo. Lo ya enviado no se puede retirar.</li></ul>
   <div className="access-confirm"><button type="button" className="primary" disabled={busy} onClick={()=>void change({enabled:true,notice_version:NOTICE})}>Activar para la familia</button><button type="button" className="secondary" disabled={busy} onClick={()=>setReading(false)}>Dejar apagada</button></div></div>}
 </section>;
}

type Preview = {items:{id:string;text:string;product_ids:string[]}[];products:{id:string;name:string}[];excluded:{text:string;reason:'private'|'too_long'|'attempts'}[];waiting:number;fingerprint:string};
type Sent = {proposed:number;unknown:number};
const staysBecause={private:'Puede tener un dato personal.',too_long:'Es demasiado largo.',attempts:'La IA ya lo ha intentado tres veces.'};
const count=(n:number,one:string,many:string)=>`${n} ${n===1?one:many}`;
const toggled=(list:string[],id:string)=>list.includes(id)?list.filter(x=>x!==id):[...list,id];

/** Shows what would leave for the AI and sends only what stays checked. */
export function AiPreview({api,doubts,onSent}:{api:Api;doubts:unknown;onSent:()=>Promise<void>}){
 const [enabled,setEnabled]=useState(false);
 const [preview,setPreview]=useState<Preview|null>(null);
 const [removed,setRemoved]=useState<string[]>([]);
 const [result,setResult]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 useEffect(()=>{let active=true;api('ai/settings').then(r=>{if(active)setEnabled(!!r.enabled);}).catch(()=>{});return()=>{active=false;};},[]);
 // An answered doubt makes the texts on screen out of date.
 useEffect(()=>setPreview(null),[doubts]);
 if(!enabled)return null;
 async function open(){
  setBusy(true);setError('');setResult('');
  try{setPreview(await api('product-suggestions/preview','POST'));setRemoved([]);}
  catch(e){setError(e instanceof Error?e.message:'No se ha podido preparar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 async function send(shown:Preview){
  setBusy(true);setError('');
  const taken=(list:{id:string}[])=>list.map(x=>x.id).filter(id=>removed.includes(id));
  try{
   const sent:Sent=await api('product-suggestions','POST',{fingerprint:shown.fingerprint,removed_items:taken(shown.items),removed_products:taken(shown.products)});
   setResult((sent.proposed?`La IA propone ${count(sent.proposed,'producto','productos')}. ${sent.proposed===1?'Míralo':'Míralos'} en la lista y decide tú.`:'La IA no ha reconocido ningún producto.')+(sent.proposed&&sent.unknown?` No sabe ${count(sent.unknown,'texto','textos')}.`:''));
  }catch(e){setError(e instanceof Error?e.message:'No sabemos si la IA ha respondido. Puedes seguir a mano.');}
  // Whatever happened, these texts have to be read again before another try.
  finally{setPreview(null);await onSent().catch(()=>{});setBusy(false);}
 }
 if(!preview)return <section className="panel access-panel ai-preview" aria-label="Pedir ayuda a la IA">
  <h2>¿Te ayuda la IA?</h2><p>Primero verás los textos que saldrían de vuestra casa. Al pulsar no se envía nada.</p>
  {error&&<div className="alert" role="alert">{error}</div>}{result&&<div className="notice" role="status">{result}</div>}
  <button type="button" className="secondary" disabled={busy} onClick={()=>void open()}>{busy?'Preparando…':'Ver qué se enviaría'}</button>
 </section>;
 const kept=preview.items.filter(i=>!removed.includes(i.id));
 // A name only goes with a text that uses it.
 const names=preview.products.filter(p=>kept.some(i=>i.product_ids.includes(p.id)));
 const choice=(id:string,label:string)=><label className="check" key={id}><input type="checkbox" disabled={busy} checked={!removed.includes(id)} onChange={()=>setRemoved(toggled(removed,id))}/><span>{label}</span></label>;
 return <section className="panel access-panel ai-preview" aria-label="Pedir ayuda a la IA">
  <h2>Esto es lo que saldría</h2>
  <p>Léelo y quita lo que incluya un nombre de persona, una dirección u otro dato vuestro. La app no los reconoce todos.</p>
  {!preview.items.length&&<p>Ahora no hay ningún texto que se pueda enviar.</p>}
  {!!preview.items.length&&<fieldset><legend>Textos de vuestros tickets</legend>{preview.items.map(i=>choice(i.id,i.text))}</fieldset>}
  {!!names.length&&<fieldset><legend>Nombres de productos parecidos</legend>{names.map(p=>choice(p.id,p.name))}</fieldset>}
  {!!preview.excluded.length&&<div className="ai-stays"><h3>Se queda en casa</h3><ul>{preview.excluded.map(e=><li key={e.text}><strong>{e.text}</strong> {staysBecause[e.reason]}</li>)}</ul></div>}
  {preview.waiting>0&&<p>{count(preview.waiting,'texto espera','textos esperan')} a otra consulta.</p>}
  <p role="status"><strong>{kept.length===1?'Saldría':'Saldrían'} {count(kept.length,'texto','textos')} y {count(names.filter(p=>!removed.includes(p.id)).length,'nombre','nombres')}.</strong> Los recibe Anthropic, la empresa de Claude.</p>
  <div className="access-confirm">{!!kept.length&&<button type="button" className="primary" disabled={busy} onClick={()=>void send(preview)}>{busy?'Preguntando…':'Enviar a la IA'}</button>}<button type="button" className="secondary" disabled={busy} onClick={()=>setPreview(null)}>Cerrar</button></div>
 </section>;
}
