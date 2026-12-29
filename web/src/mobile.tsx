import React, { useState } from 'react';
export type View = 'home'|'pantry'|'capture'|'menus'|'savings'|'compare'|'profile'|'review';
export type Api = (path:string,method?:string,body?:unknown,headers?:Record<string,string>)=>Promise<any>;
export type Receipt = {id:string;purchase_date:string|null;total_amount:string|null;status:string;lines:{description:string;quantity:string;unit:string;line_total:string}[]};
export type Purchase = {id:string;description:string;quantity:string;unit:string;expiry_date:string|null};
export type Analytics = {confirmed_count:number;confirmed_total:string;pending_count:number};
export const money=(value:string)=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR'}).format(Number(value));
export const receiptDate=(value:string|null)=>value?new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(value+'T12:00:00Z')):'Fecha pendiente';
const quantity=(value:string)=>new Intl.NumberFormat('es-ES',{maximumFractionDigits:3}).format(Number(value));
export function Icon({name,size=22}:{name:string;size?:number}){
 const paths:Record<string,React.ReactNode>={
 home:<><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/></>,
 pantry:<><rect x="4" y="3" width="16" height="18" rx="3"/><path d="M4 11h16M8 7h2M8 15h2"/></>,
 camera:<><path d="M8 6 9.5 3h5L16 6h4a1 1 0 0 1 1 1v12H3V7a1 1 0 0 1 1-1z"/><circle cx="12" cy="12" r="4"/></>,
 menus:<><path d="M5 3v6m3-6v6M2 3v6a3 3 0 0 0 6 0M5 12v9M19 3c-4 3-5 8-2 10h3M20 3v18"/></>,
 savings:<><path d="M4 20V9m8 11V4m8 16V12M2 21h20"/></>,
 user:<><circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></>,
 arrow:<path d="m9 5 7 7-7 7"/>,
 receipt:<><path d="M5 3h14v18l-3-2-4 2-4-2-3 2zM9 7h6M9 11h6M9 15h3"/></>,
 compare:<><path d="M3 6h18M3 12h18M3 18h18"/><circle cx="8" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="10" cy="18" r="2"/></>,
 leaf:<><path d="M20 3C9 1 2 7 6 15c8 6 16-2 14-12ZM4 21 17 7"/></>,
 check:<path d="m5 12 4 4L19 6"/>,
 refresh:<><path d="M20 8a8 8 0 1 0 0 8M20 3v5h-5"/></>,
 image:<><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8" cy="8" r="2"/><path d="m3 18 6-6 4 4 3-4 5 6"/></>,
 };
 return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]||paths.receipt}</svg>;
}
export function BottomNav({view,onChange}:{view:View;onChange:(view:View)=>void}){
 return <nav className="bottom-nav" aria-label="Navegación principal">{[['home','Inicio'],['pantry','Despensa'],['capture','Cámara'],['menus','Menús'],['savings','Ahorro']].map(([key,label])=><button key={key} className={(key==='capture'?'nav-camera ':'')+(view===key?'selected':'')} aria-current={view===key?'page':undefined} onClick={()=>onChange(key as View)}><span className="nav-icon"><Icon name={key==='capture'?'camera':key}/></span><span>{label}</span></button>)}</nav>;
}
function DeleteReceipt({receipt,onDelete}:{receipt:Receipt;onDelete:(id:string)=>Promise<void>}){
 const [asking,setAsking]=useState(false);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 async function remove(){
  setBusy(true);setError('');
  try{await onDelete(receipt.id);}
  catch(e){setError(e instanceof Error?e.message:'No se ha podido borrar. Puedes reintentar.');setBusy(false);}
 }
 return <div className="receipt-delete">{error&&<div className="alert" role="alert">{error}</div>}{asking?<div className="access-confirm"><p>Dejará de contar en tus gastos y tu despensa, para toda la casa. No se puede deshacer.</p><button type="button" className="danger" disabled={busy} onClick={()=>void remove()}>{busy?'Borrando…':'Sí, borrar ticket'}</button><button type="button" className="secondary" disabled={busy} onClick={()=>setAsking(false)}>Cancelar</button></div>:<button type="button" className="text-action" onClick={()=>setAsking(true)}>Borrar este ticket</button>}</div>;
}
export function Home({analytics,receipts,doubts,onNavigate,onDelete,loading}:{doubts:number;onDelete:(id:string)=>Promise<void>;analytics:Analytics|null;receipts:Receipt[]|null;onNavigate:(view:View)=>void;loading:boolean}){
 const [all,setAll]=useState(false);
 const sorted=[...(receipts||[])].sort((a,b)=>(b.purchase_date||'').localeCompare(a.purchase_date||''));
 const recent=all?sorted:sorted.slice(0,5);
 return <>
 <div className="view-heading"><span className="eyebrow">TU DÍA A DÍA</span><h1>Tu casa,<br/><span>en orden.</span></h1><p>Lo que compras, lo que registras y lo que decides. En un mismo lugar.</p></div>
 <section className="spending-card"><div><span>Gasto confirmado</span><strong>{analytics?money(analytics.confirmed_total):'—'}</strong><p>Total registrado · todas las fechas</p></div><span className="round-icon"><Icon name="savings" size={28}/></span><div className="spending-bottom"><span>{analytics?`${analytics.confirmed_count} tickets confirmados`:'Datos pendientes de cargar'}</span><span>{analytics?`${analytics.pending_count} por revisar`:'—'}</span></div></section>
 <div className="home-shortcuts"><button className="shortcut" onClick={()=>onNavigate('capture')}><span className="tile-icon"><Icon name="camera"/></span><strong>Añadir un ticket</strong><span>Una foto para empezar</span><Icon name="arrow" size={17}/></button><button className="shortcut" onClick={()=>onNavigate('pantry')}><span className="tile-icon lavender"><Icon name="pantry"/></span><strong>Ver mi despensa</strong><span>Según compras confirmadas</span><Icon name="arrow" size={17}/></button></div>
 {doubts>0&&<button className="comparator-link" onClick={()=>onNavigate('review')}><span className="round-icon"><Icon name="receipt"/></span><div><strong>{doubts===1?'1 producto por reconocer':`${doubts} productos por reconocer`}</strong><p>Dinos qué son y los recordaremos en tu próxima compra.</p></div><Icon name="arrow" size={18}/></button>}
 <button className="comparator-link" onClick={()=>onNavigate('compare')}><span className="round-icon"><Icon name="compare"/></span><div><strong>Compra con perspectiva</strong><p>Compara tu cesta y consulta las fuentes de tu zona.</p></div><Icon name="arrow" size={18}/></button>
 <section className="recent-section"><div className="section-heading"><h2>Tus tickets</h2><span className="subtle">Registros cargados</span></div>{loading&&!receipts?<div className="soft-empty" role="status">Cargando tus compras…</div>:receipts===null?<div className="soft-empty">No hemos podido cargar los tickets. Puedes volver a consultar tus datos.</div>:!recent.length?<div className="soft-empty"><Icon name="receipt" size={30}/><h3>Tu primera compra empieza aquí</h3><p>Fotografía un ticket para extraer sus datos y revisarlos antes de guardarlo.</p><button className="text-action" onClick={()=>onNavigate('capture')}>Añadir mi primer ticket <Icon name="arrow" size={15}/></button></div>:<div className="receipt-list">{recent.map(r=><details className="receipt-row" key={r.id}><summary><span className="receipt-icon"><Icon name="receipt"/></span><span className="receipt-title"><strong>{receiptDate(r.purchase_date)}</strong><small>{r.lines.length} productos · {r.status==='confirmed'?'Confirmado':'Pendiente de revisión'}</small></span><strong>{r.total_amount===null?'Pendiente':money(r.total_amount)}</strong><Icon name="arrow" size={15}/></summary><ul>{r.lines.map((line,i)=><li key={i}><span>{line.description}</span><strong>{money(line.line_total)}</strong></li>)}</ul><DeleteReceipt receipt={r} onDelete={onDelete}/></details>)}</div>}{!all&&sorted.length>5&&<button className="text-action" onClick={()=>setAll(true)}>Ver los {sorted.length} tickets</button>}</section>
 </>;
}
export function Pantry({items,loading}:{items:Purchase[]|null;loading:boolean}){
 return <><div className="view-heading"><span className="eyebrow">LO QUE HAS COMPRADO</span><h1>Tu despensa.</h1><p>Una vista de los productos que has registrado para tu familia.</p></div><div className="projection-note"><Icon name="pantry"/><div><strong>Según compras confirmadas; consumo pendiente</strong><p>Estas cantidades reflejan compras registradas. Aún no descontamos lo que consumes ni verificamos existencias físicas.</p></div></div>{loading&&items===null?<div className="soft-empty">Cargando productos…</div>:items===null?<div className="soft-empty">No se han podido consultar las compras.</div>:!items.length?<div className="soft-empty"><Icon name="pantry" size={36}/><h3>Aquí aparecerán tus productos</h3><p>Cuando un ticket quede confirmado, sus productos se añadirán a esta vista.</p></div>:<section className="pantry-list">{items.map(item=><article className="pantry-row" key={item.id}><span className="tile-icon"><Icon name="leaf"/></span><div><h3>{item.description}</h3><p>{item.expiry_date?'Caducidad impresa: '+receiptDate(item.expiry_date):'Caducidad no registrada'}</p></div><strong>{quantity(item.quantity)} <small>{item.unit==='unit'?'ud.':item.unit}</small></strong></article>)}</section>}<div className="capability-note"><strong>Congelador y consumo</strong><p>Su seguimiento todavía no está disponible. No inferimos dónde guardas tus productos.</p></div></>;
}
export function Menus(){return <><div className="view-heading"><span className="eyebrow">UN POCO MÁS DE CALMA</span><h1>Ideas para<br/><span>tu mesa.</span></h1><p>La planificación empieza por conocer lo que tienes y lo que necesitas.</p></div><section className="unavailable-card"><span className="feature-art"><Icon name="menus" size={62}/></span><span className="badge">En preparación</span><h2>Los menús llegarán<br/>a su tiempo.</h2><p>La planificación de menús todavía no está disponible. Primero necesitamos un seguimiento fiable de tus existencias y de las preferencias de tu familia.</p><div className="capability-note">No se han generado recetas ni reservado productos.</div></section></>;}
export function Savings({analytics}:{analytics:Analytics|null}){return <><div className="view-heading"><span className="eyebrow">CADA EURO, CON CONTEXTO</span><h1>Una mirada<br/><span>a tus compras.</span></h1><p>Antes de medir el ahorro, los datos tienen que contar lo que realmente ha pasado.</p></div><section className="savings-summary"><article><span>Gasto confirmado</span><strong>{analytics?money(analytics.confirmed_total):'—'}</strong><small>Total registrado · sin periodo mensual aplicado</small></article><article><span>Tickets confirmados</span><strong>{analytics?.confirmed_count??'—'}</strong><small>{analytics?`${analytics.pending_count} pendientes de revisión`:'Datos sin cargar'}</small></article></section><section className="unavailable-card savings-note"><span className="feature-art"><Icon name="savings" size={48}/></span><h2>El ahorro aún<br/>no está medido.</h2><p>El gasto registrado no demuestra un ahorro. Todavía no hay una medida del ahorro conseguido, una previsión anual ni una comparación histórica completa.</p></section></>;}

