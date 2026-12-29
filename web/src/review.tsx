import React, { useEffect, useState } from 'react';
import {Icon,type Api} from './mobile';
import {AiPreview} from './ai';
export type Doubt = {id:string;text:string;store:string|null;unit:string;occurrences:number;last_purchase:string|null;proposal:Proposal|null};
type Product = {id:string;name:string;unit:string};
type Proposal = {kind:'product';product:Product}|{kind:'new';name:string}|{kind:'unknown'};
const units:Record<string,string>={unit:'Unidades',kg:'Kilos',l:'Litros'};
const same=(a:string,b:string)=>a.trim().replace(/\s+/g,' ').toLocaleLowerCase('es')===b.trim().replace(/\s+/g,' ').toLocaleLowerCase('es');

function Answer({doubt,api,onDone}:{doubt:Doubt;api:Api;onDone:(message:string)=>Promise<void>}){
 const [name,setName]=useState('');
 const [unit,setUnit]=useState(doubt.unit);
 const [found,setFound]=useState<Product[]|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 useEffect(()=>{
  let active=true;
  setFound(null);
  const timer=setTimeout(()=>{api('products?limit=8&q='+encodeURIComponent(name.trim())).then(r=>{if(active){setFound(r.items);setError('');}}).catch(e=>{if(active)setError(e.message);});},name?250:0);
  return()=>{active=false;clearTimeout(timer);};
 },[name]);
 async function send(body:unknown){
  setBusy(true);setError('');
  try{const result=await api('product-reviews/'+doubt.id+'/resolve','POST',body);await onDone(`«${doubt.text}» queda guardado como ${result.product.name}.`);}
  catch(e){setError(e instanceof Error?e.message:'No se ha podido guardar. Puedes reintentar.');}
  finally{setBusy(false);}
 }
 const canCreate=!!name.trim()&&found!==null&&!found.some(p=>same(p.name,name));
 const proposal=doubt.proposal;
 return <div className="review-answer">
  {proposal?.kind==='unknown'&&<p className="note">La IA no sabe qué es. Dínoslo tú.</p>}
  {proposal&&proposal.kind!=='unknown'&&<div className="ai-proposal"><p>La IA cree que es <strong>{proposal.kind==='new'?proposal.name:proposal.product.name}</strong>. Puede equivocarse.</p><button type="button" className="primary" disabled={busy} onClick={()=>send(proposal.kind==='new'?{new_product:{name:proposal.name,unit}}:{product_id:proposal.product.id})}>{proposal.kind==='new'?'Sí, crear producto':'Sí, es este'}</button></div>}
  <label className="field">Busca o escribe el producto<input maxLength={200} value={name} disabled={busy} placeholder="Ej.: macarrones" autoComplete="off" onChange={e=>setName(e.target.value)}/></label>
  {error&&<div className="alert" role="alert">{error}</div>}
  {!!found?.length&&<div className="review-options" role="group" aria-label="Productos de tu catálogo">{found.map(p=><button type="button" key={p.id} disabled={busy} onClick={()=>send({product_id:p.id})}>{p.name}<Icon name="check" size={16}/></button>)}</div>}
  {found?.length===0&&!name.trim()&&<p className="note">Tu catálogo está vacío. Escribe un nombre para crear el primer producto.</p>}
  {canCreate&&<div className="review-create"><label className="field">Se compara por<select value={unit} disabled={busy} onChange={e=>setUnit(e.target.value)}>{Object.entries(units).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label><button type="button" className="primary" disabled={busy} onClick={()=>send({new_product:{name:name.trim(),unit}})}>{busy?'Guardando…':'Crear producto'}</button></div>}
 </div>;
}

export function Review({doubts,total,api,onResolved}:{doubts:Doubt[]|null;total:number;api:Api;onResolved:()=>Promise<void>}){
 const [open,setOpen]=useState<string|null>(null);
 const [notice,setNotice]=useState('');
 return <><div className="view-heading"><span className="eyebrow">UNA VEZ Y LISTO</span><h1>¿Qué producto<br/><span>es este?</span></h1><p>Dinos qué compraste y lo reconoceremos la próxima vez en la misma tienda.</p></div>
 {notice&&<div className="notice" role="status">{notice}</div>}
 {doubts===null?<div className="soft-empty">No hemos podido cargar los productos por reconocer. Vuelve a Inicio y actualiza los datos.</div>:!doubts.length?<div className="soft-empty"><Icon name="check" size={30}/><h3>Todo reconocido</h3><p>No quedan productos por revisar en tus tickets confirmados.</p></div>:
 <><AiPreview api={api} doubts={doubts} onSent={onResolved}/><section className="review-list" aria-label="Productos por reconocer"><p className="note">{total===1?'Queda 1 producto':`Quedan ${total} productos`}. Una respuesta guardada no se puede cambiar todavía desde la app.</p>{doubts.map(doubt=><article className="review-card" key={doubt.id}>
  <button type="button" className="review-heading" aria-expanded={open===doubt.id} onClick={()=>{setNotice('');setOpen(open===doubt.id?null:doubt.id);}}><span><strong>{doubt.text}</strong><small>{doubt.store||'Tienda sin identificar'} · {doubt.occurrences===1?'aparece 1 vez':`aparece ${doubt.occurrences} veces`}{doubt.proposal&&doubt.proposal.kind!=='unknown'?' · propuesta de la IA':''}</small></span><Icon name="arrow" size={17}/></button>
  {open===doubt.id&&<Answer doubt={doubt} api={api} onDone={async message=>{setNotice(message);await onResolved();}}/>}
 </article>)}</section></>}</>;
}
