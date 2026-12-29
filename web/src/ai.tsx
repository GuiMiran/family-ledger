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
