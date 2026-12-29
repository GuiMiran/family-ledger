"""Synthetic browser interaction evidence only; no live household or OCR claim."""
import json, base64, mimetypes, os, shutil
from urllib.parse import parse_qs, urlsplit
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from playwright.sync_api import sync_playwright, expect
profile={'family_name':None,'postal_code':None,'preferred_stores':[],'basket':[],'club_memberships':[],'coupons_enabled':False,'max_age_hours':24,'max_budget':None}
parsed={'supermarket_key':'generic','purchase_date':None,'total_amount':None,'total_vat':None,'total_discounts':'0','discount_lines_total':'0','lines':[{'line_number':1,'raw_text':'SYNTHETIC 2.50','description':'Producto sintético de prueba','quantity':'1','unit':'unit','unit_price':'2.50','line_total':'2.50','discount_amount':'0','confidence':0.8}], 'pending_fields':[{'field_path':'purchase_date','confidence':0},{'field_path':'total_amount','confidence':0},{'field_path':'lines[0].line_total','confidence':0.4}], 'overall_confidence':0.5}
Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp')).mkdir(parents=True,exist_ok=True)
PRIVATE_INVITE=os.environ.get('UI_TEST_PRIVATE_INVITE')=='1'
calls=[]; saves=[]; answers=[]
doubts=[{'id':'synthetic-doubt-1','text':'SYNTHETIC QX 5KG','store':'Tienda sintética','unit':'kg','occurrences':2,'last_purchase':'2025-02-03'},{'id':'synthetic-doubt-2','text':'SYNTHETIC ZW','store':None,'unit':'unit','occurrences':1,'last_purchase':None}]
products=[{'id':'synthetic-product','name':'Pasta sintética','unit':'kg'}]
def route_handler(route):
 req=route.request;path=req.url.split('/api/v1/')[1];calls.append(path)
 if path=='access/exchange':
  assert req.headers.get('authorization') is None
  assert req.post_data_json=={'invitation':'synthetic-browser-invitation-1234567890'}
  return route.fulfill(json={'member':{'name':'Persona sintética','admin':False}},headers={'Cache-Control':'no-store'})
 if PRIVATE_INVITE:
  # The session cookie is HttpOnly; the page only proves that the request is its own.
  assert req.headers.get('authorization') is None
  if path=='access/session':return route.fulfill(json={'member':{'name':'Persona sintética','admin':False}},headers={'Cache-Control':'no-store'})
  assert req.headers.get('x-family-ledger')=='app'
 else:assert req.headers.get('authorization')=='Bearer synthetic-browser-session'
 if path=='shopping/profile':
  if req.method=='PUT':profile.update(req.post_data_json)
  data=profile
 elif path=='shopping/compare':data={'comparison':{'postal_code':None,'coverage':0,'items':[]},'coverage':[]}
 elif path.startswith('receipts?'):data=[]
 elif path.startswith('inventory?'):data={'projection':'confirmed_purchases_not_consumption_balance','items':[]}
 elif path=='analytics':data={'confirmed_count':0,'confirmed_total':'0.00','pending_count':len(saves)>1}
 elif path=='dashboard':data={'confirmed_count':0,'confirmed_total':'0.00','pending_count':0,'monthly':[],'by_supermarket':[],'confirmed_discounts':None,'savings':None,'waste':None}
 elif path=='ai/settings':data={'available':False,'enabled':False,'can_enable':False,'notice_version':1,'used_usd':'0.00','limit_usd':None}
 elif path.startswith('product-reviews?'):data={'total':len(doubts),'items':list(doubts)}
 elif path.startswith('products?'):
  term=parse_qs(urlsplit(req.url).query).get('q',[''])[0].lower()
  data={'items':[x for x in products if term in x['name'].lower()]}
 elif path.startswith('product-reviews/'):
  answers.append((path,req.post_data_json))
  if len(answers)==1:return route.fulfill(status=503,json={'detail':'Synthetic temporary failure'})
  doubts[:]=[x for x in doubts if x['id'] not in path]
  data={'product':{'id':'x','name':(req.post_data_json.get('new_product') or products[0])['name'],'unit':'kg'},'resolved':1}
 elif path=='receipts/extract':
  assert 'multipart/form-data' in req.headers['content-type']
  data={'parsed_receipt':parsed,'unread_lines':[{'description':'PRODUCTO ILEGIBLE','quantity':'2'}],'ocr':{'provider':'tesseract','confidence':None},'warnings':[]}
 elif path.startswith('receipt-duplicates?'):data={'items':[]}
 elif path=='receipts':
  saves.append((req.headers['idempotency-key'],req.post_data_json))
  if len(saves)==1:return route.fulfill(status=503,json={'detail':'Synthetic temporary failure'})
  data={'id':'synthetic-receipt','status':'confirmed','purchase_date':'2025-02-03','total_amount':'5.70','lines':parsed['lines']}
 else:raise AssertionError(path)
 route.fulfill(json=data,headers={'Cache-Control':'no-store'})
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=os.environ.get('UI_BROWSER_EXECUTABLE') or shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'] + (['--single-process','--no-zygote'] if os.environ.get('UI_BROWSER_SINGLE_PROCESS') == '1' else []))
 page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
 def static_route(route):
  file=(ROOT/'web/dist') / (urlsplit(route.request.url).path.lstrip('/') or 'index.html')
  if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
  else:route.fulfill(status=404)
 page.route('**/*',static_route)
 page.route('**/api/v1/**',route_handler)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:4179/#'+('invite=synthetic-browser-invitation-1234567890' if PRIVATE_INVITE else 'token=synthetic-browser-session'))
 expect(page.get_by_role('heading',name='Tu casa, en orden.')).to_be_visible()
 assert '#' not in page.url
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path=str(Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp'))/'family-ui-home-mobile.png'),full_page=True)
 # Manual product review: choose one, retry after a failure, create another.
 page.get_by_role('button',name='2 productos por reconocer').click()
 page.get_by_role('button',name='SYNTHETIC QX 5KG').click()
 page.get_by_label('Busca o escribe el producto').fill('pasta')
 option=page.get_by_role('button',name='Pasta sintética',exact=True)
 expect(option).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path=str(Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp'))/'family-ui-review-mobile.png'),full_page=True)
 option.click()
 expect(page.get_by_role('alert')).to_contain_text('Puedes reintentar')
 expect(page.get_by_label('Busca o escribe el producto')).to_have_value('pasta')
 option.click()
 expect(page.get_by_role('status')).to_contain_text('queda guardado como Pasta sintética')
 page.get_by_role('button',name='SYNTHETIC ZW').click()
 page.get_by_label('Busca o escribe el producto').fill('Avena sintética')
 page.get_by_label('Se compara por').select_option('kg')
 page.get_by_role('button',name='Crear producto').click()
 expect(page.get_by_role('heading',name='Todo reconocido')).to_be_visible()
 assert answers==[('product-reviews/synthetic-doubt-1/resolve',{'product_id':'synthetic-product'})]*2+[('product-reviews/synthetic-doubt-2/resolve',{'new_product':{'name':'Avena sintética','unit':'kg'}})]
 page.get_by_role('button',name='Inicio',exact=True).click()
 expect(page.get_by_text('por reconocer')).to_have_count(0)
 calls.clear()
 page.get_by_role('button',name='Perfil de mi familia',exact=True).click()
 expect(page.get_by_label('Código postal',exact=True)).to_have_value('')
 assert page.get_by_role('button',name='Guardar preferencias').is_enabled()
 assert page.get_by_role('button',name='Actualizar precios').is_disabled()
 assert page.get_by_label('Mercadona',exact=True).is_checked() is False
 page.get_by_role('button',name='Guardar preferencias').click()
 expect(page.get_by_role('status').filter(has_text='Preferencias guardadas.')).to_be_visible()
 expect(page.get_by_text('Ayuda de la IA')).to_have_count(0)
 assert profile['postal_code'] is None and profile['basket']==[] and profile['preferred_stores']==[]
 page.get_by_label('Añadir un producto a tu cesta').select_option('eggs_m')
 page.get_by_role('button',name='Añadir producto +').click()
 expect(page.get_by_label('Nombre en tu cesta')).to_have_value('Huevos tamaño M')
 page.get_by_role('button',name='Quitar Huevos tamaño M').click()
 expect(page.get_by_text('Tu cesta está vacía.',exact=False)).to_be_visible()
 page.get_by_role('button',name='Cámara',exact=True).click()
 page.get_by_label('Fotografiar o seleccionar ticket').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl6nE0AAAAASUVORK5CYII=')})
 expect(page.get_by_role('heading',name='Corrige lo que falta.')).to_be_visible()
 save_button=page.get_by_role('button',name='Guardar ticket',exact=True)
 expect(page.get_by_text('No hemos podido leer el importe.')).to_be_visible()
 expect(save_button).to_be_disabled()
 page.get_by_label('Importe (€)').last.fill('3,20')
 page.get_by_label('Fecha de compra').fill('2025-02-03')
 page.get_by_label('Total pagado (€)').fill('6')
 expect(page.get_by_text('Los productos suman 5,70')).to_contain_text('Faltan 0,30')
 expect(save_button).to_be_disabled()
 page.get_by_role('button',name='Usar 5,70').click()
 expect(page.get_by_text('Los productos y el total cuadran.')).to_be_visible()
 page.screenshot(path=str(Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp'))/'family-ui-capture-mobile.png'),full_page=True)
 save_button.click()
 expect(page.get_by_role('alert')).to_be_visible()
 save_button.click()
 expect(page.get_by_role('heading',name='Ticket guardado',exact=True)).to_be_visible()
 assert len(saves)==2 and saves[0]==saves[1]
 sent=saves[0][1]
 assert sent['pending_fields']==[] and sent['purchase_date']=='2025-02-03' and sent['total_amount']=='5.70'
 assert [(x['line_number'],x['quantity'],x['line_total'],x['unit_price'],x['confidence']) for x in sent['lines']]==[(1,'1','2.50','2.50',1),(2,'2','3.20','1.6000',1)]
 # One identity per submission: the uncertain retry asked for repeated receipts only once.
 assert sum(c.startswith('receipt-duplicates?') for c in calls)==1
 assert calls.count('analytics')==1 and calls.count('inventory?limit=100')==1
 page.get_by_role('button',name='Despensa',exact=True).click()
 expect(page.get_by_text('Según compras confirmadas; consumo pendiente',exact=True)).to_be_visible()
 page.get_by_role('button',name='Menús',exact=True).click()
 expect(page.get_by_text('En preparación',exact=True)).to_be_visible()
 page.get_by_role('button',name='Ahorro',exact=True).click()
 expect(page.get_by_role('heading',name='El ahorro aún no está medido.')).to_be_visible()
 assert page.locator('.monthly-chart').count()==0
 page.screenshot(path=str(Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp'))/'family-ui-savings-mobile.png'),full_page=True)
 assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
 assert not errors, errors
 page.set_viewport_size({'width':1280,'height':900});page.get_by_role('button',name='Inicio',exact=True).click()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path=str(Path(os.environ.get('UI_SCREENSHOT_DIR','/tmp'))/'family-ui-home-desktop.png'),full_page=True)
 browser.close()
 print(json.dumps({'result':'passed','scope':'synthetic Chromium UI interactions','widths':[390,1280],'save_retries_same_key_and_payload':True,'unread_amount_blocks_saving':True,'runtime_errors':errors}))
