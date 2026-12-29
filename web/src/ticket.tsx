import React, { useRef, useState } from 'react';
import {Icon,money,receiptDate,type Api,type Receipt} from './mobile';
type ParsedLine = {line_number:number;raw_text:string;description:string;quantity:string;unit:string;line_total:string;unit_price?:string|null;confidence?:number;[key:string]:unknown};
type ParsedReceipt = {supermarket_key:string;purchase_date:string|null;total_amount:string|null;total_vat:string|null;discount_lines_total?:string;total_discounts?:string;overall_confidence?:number;lines:ParsedLine[];pending_fields:{field_path:string}[];[key:string]:unknown};
type Extraction = {parsed_receipt:ParsedReceipt;unread_lines?:{description:string;quantity:string}[]};
type Row = {key:string;from:ParsedLine|null;description:string;quantity:string;unit:string;amount:string;open:boolean;hint:string};
type Draft = {base:ParsedReceipt;store:string;date:string;total:string;discount:string;vat:string;rows:Row[];manual:boolean};
const stores:[string,string][]=[['mercadona','Mercadona'],['lidl','Lidl'],['carrefour','Carrefour'],['dia','DIA'],['condis','Condis'],['makro','Makro'],['unknown','Otra tienda']];
const unitNames:Record<string,string>={unit:'ud.',kg:'kg',l:'l'};
const cents=(value:string)=>/^\d{1,8}([.,]\d{1,2})?$/.test(value.trim())?Math.round(Number(value.trim().replace(',','.'))*100):null;
const amountOf=(value:string)=>{const n=Number(value.trim().replace(',','.'));return /^\d{1,7}([.,]\d{1,3})?$/.test(value.trim())&&n>0?n:null;};
const typed=(value:string|null|undefined)=>value==null?'':String(value).replace('.',',');
const plain=(value:string)=>value.includes('.')?value.replace(/\.?0+$/,''):value;
const euros=(value:number)=>(value/100).toFixed(2);
const show=(value:number)=>money(euros(value));
const today=()=>new Date().toLocaleDateString('sv-SE');
const emptyRow=():Row=>({key:crypto.randomUUID(),from:null,description:'',quantity:'1',unit:'unit',amount:'',open:true,hint:''});
const byHand=():Draft=>({base:{supermarket_key:'unknown',purchase_date:null,total_amount:null,total_vat:null,overall_confidence:1,lines:[],pending_fields:[]},store:'unknown',date:today(),total:'',discount:'',vat:'',rows:[emptyRow()],manual:true});

function fromPhoto({parsed_receipt:base,unread_lines=[]}:Extraction):Draft{
 const doubtful=new Set(base.pending_fields.map(f=>f.field_path.match(/^lines\[(\d+)\]/)?.[1]).filter(Boolean).map(Number));
 const generic=base.lines.length>0&&base.lines.every(l=>doubtful.has(l.line_number-1));
 const rows:Row[]=base.lines.map(l=>{const check=doubtful.has(l.line_number-1);return {key:crypto.randomUUID(),from:l,description:l.description,quantity:typed(plain(l.quantity)),unit:l.unit,amount:typed(l.line_total),open:check&&!generic,hint:check&&!generic?'Comprueba este producto con el ticket.':''};});
 for(const l of unread_lines)rows.push({...emptyRow(),description:l.description,quantity:l.quantity,hint:'No hemos podido leer el importe.'});
 const discount=Number(base.discount_lines_total||0);
 return {base,store:stores.some(s=>s[0]===base.supermarket_key)?base.supermarket_key:'unknown',date:base.purchase_date||'',total:typed(base.total_amount),discount:discount?typed(base.discount_lines_total):'',vat:typed(base.total_vat),rows,manual:false};
}

// Amounts are added in cents, the same check that the server repeats before saving.
function review(d:Draft){
 let sum=0;
 for(const r of d.rows)sum+=cents(r.amount)??0;
 const discount=d.discount.trim()?cents(d.discount):0;
 const vat=d.store==='makro'?cents(d.vat):0;
 const expected=sum-(discount??0)+(vat??0);
 const total=cents(d.total);
 const missing=d.rows.find(r=>!r.description.trim()||cents(r.amount)===null||amountOf(r.quantity)===null);
 const problem=!d.rows.length?'Añade al menos un producto.':missing?(missing.description.trim()?`Revisa «${missing.description.trim()}»: falta el importe o la cantidad.`:'Hay un producto sin nombre.'):!d.date?'Falta la fecha de compra.':d.date>today()?'La fecha es posterior a hoy.':discount===null?'Revisa los descuentos.':vat===null?'Falta el IVA total del ticket.':total===null?'Falta el total del ticket.':expected<0?'Los descuentos superan la compra.':'';
 return {sum,expected,total,problem,difference:total===null?null:total-expected};
}

function payloadOf(d:Draft):ParsedReceipt{
 const total=cents(d.total)!;
 const vat=d.vat.trim()?cents(d.vat):null;
 const discount=d.discount.trim()?cents(d.discount)!:0;
 const sameDiscount=discount===Math.round(Number(d.base.discount_lines_total||0)*100);
 return {...d.base,supermarket_key:d.store,purchase_date:d.date,total_amount:euros(total),total_vat:vat!==null&&vat<=total?euros(vat):null,
  discount_lines_total:euros(discount),total_discounts:sameDiscount?d.base.total_discounts||'0':euros(discount),pending_fields:[],
  lines:d.rows.map((r,i)=>{
   const quantity=amountOf(r.quantity)!,amount=cents(r.amount)!,description=r.description.trim();
   const same=!!r.from&&r.from.description===description&&Number(r.from.quantity)===quantity&&r.from.unit===r.unit&&Math.round(Number(r.from.line_total)*100)===amount;
   // A person has compared every line with the paper: unchanged ones keep what was printed.
   return same?{...r.from!,line_number:i+1,confidence:1}:{...(r.from||{}),line_number:i+1,raw_text:r.from?.raw_text||description,description,quantity:String(quantity),unit:r.unit,line_total:euros(amount),unit_price:(amount/100/quantity).toFixed(4),confidence:1};
  })};
}

export function Capture({api,onSaved}:{api:Api;onSaved:()=>Promise<void>}){
 const input=useRef<HTMLInputElement>(null);
 const [draft,setDraft]=useState<Draft|null>(null);
 const [submission,setSubmission]=useState({key:'',sent:false});
 const [repeated,setRepeated]=useState(false);
 const [busy,setBusy]=useState('');
 const [error,setError]=useState('');
 const [saved,setSaved]=useState<Receipt|null>(null);
 function start(next:Draft|null){setDraft(next);setSubmission({key:crypto.randomUUID(),sent:false});setRepeated(false);setError('');setSaved(null);}
 // Different content needs a different key; an identical retry keeps it and cannot save twice.
 function edit(changes:Partial<Draft>){if(!draft)return;setDraft({...draft,...changes});setSubmission({key:crypto.randomUUID(),sent:false});setRepeated(false);setError('');}
 const editRow=(key:string,changes:Partial<Row>)=>draft&&edit({rows:draft.rows.map(r=>r.key===key?{...r,...changes}:r)});
 async function extract(file:File|undefined){
  if(!file)return;
  setError('');
  if(!['image/jpeg','image/png','image/webp'].includes(file.type)){setError('Usa una imagen JPEG, PNG o WebP. Haz otra foto si tu cámara guarda en otro formato.');return;}
  if(file.size>10*1024*1024){setError('La imagen supera 10 MB. Haz una foto con menor resolución.');return;}
  setBusy('extract');
  const body=new FormData();body.append('image',file);
  try{start(fromPhoto(await api('receipts/extract','POST',body)));window.scrollTo({top:0,behavior:'instant'});}
  catch(e){setError(e instanceof Error?e.message:'No se ha podido leer la imagen. Haz otra foto.');}
  finally{setBusy('');if(input.current)input.current.value='';}
 }
 async function save(anyway=false){
  if(!draft)return;
  const state=review(draft);
  if(state.problem||state.difference!==0)return;
  setBusy('save');setError('');
  const payload=payloadOf(draft);
  try{
   // After an uncertain answer the receipt may already be there: the same key returns it.
   if(!anyway&&!submission.sent){
    const same=await api(`receipt-duplicates?purchase_date=${payload.purchase_date}&total_amount=${payload.total_amount}`);
    if(same.items.length){setRepeated(true);return;}
   }
   setSubmission({...submission,sent:true});
   const receipt:Receipt=await api('receipts','POST',payload,{'Idempotency-Key':submission.key});
   start(null);setSaved(receipt);window.scrollTo({top:0,behavior:'instant'});await onSaved();
  }catch(e){setError(e instanceof Error?e.message:'No se ha podido guardar. Puedes reintentar.');}
  finally{setBusy('');}
 }
 const state=draft&&review(draft);
 return <><div className="view-heading"><span className="eyebrow">UNA FOTO. MENOS TRABAJO.</span><h1>Tu ticket,<br/><span>bien registrado.</span></h1><p>Fotografía, corrige lo que se haya leído mal y guarda.</p></div><input ref={input} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" aria-label="Fotografiar o seleccionar ticket" disabled={!!busy} onChange={e=>extract(e.target.files?.[0])}/>
 {error&&!draft&&<div className="alert" role="alert">{error}</div>}
 {saved&&<div className="saved-receipt" role="status"><span className="round-icon"><Icon name="check"/></span><h2>{saved.status==='confirmed'?'Ticket guardado':'Ticket guardado para revisión'}</h2><p>{saved.status==='confirmed'?'La compra ya cuenta en tus gastos y tu despensa.':'Esta compra aún no suma en tus gastos ni en la despensa.'}</p></div>}
 {!draft||!state?<section className="capture-card"><div className="camera-frame"><Icon name="receipt" size={66}/><span className="corner tl"/><span className="corner tr"/><span className="corner bl"/><span className="corner br"/></div><h2>{busy==='extract'?'Leyendo tu ticket…':'Que se vea todo el ticket.'}</h2><p>Luz natural, papel plano y una imagen enfocada. JPEG, PNG o WebP, hasta 10 MB.</p><button className="primary" disabled={!!busy} onClick={()=>input.current?.click()}><Icon name="camera" size={19}/>{busy==='extract'?'Extrayendo datos…':saved?'Fotografiar otro ticket':'Fotografiar o elegir imagen'}</button><button type="button" className="secondary by-hand" disabled={!!busy} onClick={()=>start(byHand())}>Apuntar a mano</button><span className="capture-privacy">La foto se lee en nuestro servidor y no se conserva. Nada se guarda hasta que tú lo digas.</span></section>
 :<section className="draft-review ticket-editor" aria-label="Revisar ticket"><div className="review-top"><span className="badge">Aún sin guardar</span>{!draft.manual&&<button className="text-action" disabled={!!busy} onClick={()=>input.current?.click()}>Repetir foto</button>}</div>
  <h2>{draft.manual?'Apunta tu compra.':state.problem||state.difference!==0?'Corrige lo que falta.':'¿Está todo bien?'}</h2><p className="section-copy">{draft.manual?'Escribe los productos y el total que has pagado.':'Compáralo con el papel antes de guardar.'}</p>
  <div className="ticket-facts">
   <label className="field">Tienda<select value={draft.store} disabled={!!busy} onChange={e=>edit({store:e.target.value})}>{stores.map(([key,name])=><option key={key} value={key}>{name}</option>)}</select></label>
   <label className="field">Fecha de compra<input type="date" max={today()} value={draft.date} disabled={!!busy} onChange={e=>edit({date:e.target.value})}/></label>
  </div>
  <h3>Productos</h3>
  <div className="ticket-rows">{draft.rows.map((r,i)=>{const label=r.description.trim()||`producto ${i+1}`;return r.open?<fieldset key={r.key} className={'ticket-row open '+(cents(r.amount)===null?'missing':'')} disabled={!!busy}>
    {r.hint&&<p className="hint">{r.hint}</p>}
    <label className="field">Producto<input maxLength={200} value={r.description} autoComplete="off" onChange={e=>editRow(r.key,{description:e.target.value})}/></label>
    <div className="ticket-pair"><label className="field">Cantidad ({unitNames[r.unit]||r.unit})<input inputMode="decimal" autoComplete="off" value={r.quantity} onChange={e=>editRow(r.key,{quantity:e.target.value})}/></label><label className="field">Importe (€)<input inputMode="decimal" autoComplete="off" placeholder="0,00" value={r.amount} onChange={e=>editRow(r.key,{amount:e.target.value})}/></label></div>
    <button type="button" className="text-action" aria-label={'Quitar '+label} onClick={()=>edit({rows:draft.rows.filter(x=>x.key!==r.key)})}>Quitar</button>
   </fieldset>:<div key={r.key} className="ticket-row"><span><strong>{r.description}</strong><small>{r.quantity} {unitNames[r.unit]||r.unit}</small></span><strong>{show(cents(r.amount)??0)}</strong><button type="button" className="text-action" disabled={!!busy} aria-label={'Cambiar '+label} onClick={()=>editRow(r.key,{open:true})}>Cambiar</button></div>;})}</div>
  <button type="button" className="secondary add-row" disabled={!!busy} onClick={()=>edit({rows:[...draft.rows,emptyRow()]})}>Añadir producto</button>
  <div className="ticket-facts">
   <label className="field">Descuentos (€)<input inputMode="decimal" autoComplete="off" placeholder="Ninguno" value={draft.discount} disabled={!!busy} onChange={e=>edit({discount:e.target.value})}/></label>
   {draft.store==='makro'&&<label className="field">IVA total (€)<input inputMode="decimal" autoComplete="off" value={draft.vat} disabled={!!busy} onChange={e=>edit({vat:e.target.value})}/></label>}
   <label className="field">Total pagado (€)<input inputMode="decimal" autoComplete="off" value={draft.total} disabled={!!busy} onChange={e=>edit({total:e.target.value})}/></label>
  </div>
  <div className="ticket-check" role="status">{state.problem?<p>{state.problem}</p>:state.difference!==0&&state.difference!==null?<p>Los productos suman {show(state.expected)}. {state.difference>0?`Faltan ${show(state.difference)}`:`Sobran ${show(-state.difference)}`} para llegar al total.</p>:<p className="ok">Los productos y el total cuadran.</p>}
   {(state.total===null||!!state.difference)&&state.expected>0&&!draft.rows.some(r=>cents(r.amount)===null)&&<button type="button" className="text-action" disabled={!!busy} onClick={()=>edit({total:typed(euros(state.expected))})}>Usar {show(state.expected)} como total</button>}</div>
  {error&&<div className="alert" role="alert">{error}</div>}
  {repeated?<div className="access-confirm" role="alertdialog" aria-label="Ticket repetido"><p><strong>Puede que ya lo tengas guardado.</strong> Hay otro ticket del {receiptDate(draft.date)} por {show(state.total??0)}.</p><button type="button" className="primary" disabled={!!busy} onClick={()=>start(null)}>Es el mismo, no guardar</button><button type="button" className="secondary" disabled={!!busy} onClick={()=>void save(true)}>Es otra compra, guardar</button></div>
  :<><button className="primary save-draft" disabled={!!busy||!!state.problem||state.difference!==0} onClick={()=>void save()}>{busy==='save'?'Guardando…':'Guardar ticket'}</button><button type="button" className="text-action" disabled={!!busy} onClick={()=>start(null)}>Descartar</button></>}
 </section>}
 </>;
}
