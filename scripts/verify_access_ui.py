"""Real app, real browser and a disposable SQLite database: enter, stay, invite, revoke and
decide about AI, see what would leave, send it and confirm. Synthetic data only; the AI provider
is a local double, so nothing reaches Anthropic."""
import hashlib
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.infrastructure.db.migrations import initialize_database
from app.infrastructure.db.orm import Family, NormalizationReview, Product, Receipt, ReceiptLine
from app.infrastructure.db.session import create_db_engine, create_session_factory

shots = Path(os.environ.get('UI_SCREENSHOT_DIR', '/tmp'))
shots.mkdir(parents=True, exist_ok=True)
folder = tempfile.TemporaryDirectory()
url, family, code = f'sqlite:///{folder.name}/ui.db', uuid.uuid4(), secrets.token_urlsafe(32)
TICKET = '''SYNTHETIC TEST DATA
MERCADONA
02/01/2025 10:15
Descripcion P. Unit Importe
1 OBJETO ALFA 2,00
3 OBJETO BETA 1,10 330
TOTAL (€) 5,30'''
photo = BytesIO()
Image.new('RGB', (300, 500), 'white').save(photo, format='PNG')
engine = create_db_engine(url)
initialize_database(engine)
with create_session_factory(engine).begin() as session:
    session.add(Family(id=family, name='Casa sintética'))
    session.flush()
    session.add_all([Product(canonical_name='Leche entera'), Product(canonical_name='Pan de molde'),
                     receipt := Receipt(family_id=family, status='confirmed')])
    session.flush()
    for number, text in enumerate(['LECHE ENT 6X1L', 'PAN MOLDE', 'PARA PERSONA SINTETICA', 'SOCIO SINTETICO 12', 'ZXQ RARO']):
        session.add(line := ReceiptLine(receipt_id=receipt.id, line_number=number, raw_text=text, description=text, line_total=1))
        session.flush()
        session.add(NormalizationReview(receipt_line_id=line.id, alias_text=text))
        session.flush()
SERVER = '''
import json, sys
import uvicorn
from app.domain.ocr import OCRResult
from app.domain.suggestions import Prepared, Reply
from app.main import create_app

class Double:
    def prepare(self, model, payload):
        return Prepared({'payload': payload}, 1000, 1000)

    def send(self, prepared):
        lines = json.loads(prepared.request['payload'])['lines']
        assert not any('PERSONA' in line['text'] for line in lines)
        return Reply({'answers': [{'line': line['line'], 'product': next(iter(line['options']), None), 'new_name': None}
                                  for line in lines]}, 500, 50)

class Reader:
    def extract(self, image):
        return OCRResult(sys.argv[2], provider='synthetic-test')

uvicorn.run(create_app(ai_provider=Double(), ocr_provider=Reader()), port=int(sys.argv[1]), log_level='warning')
'''
with socket.socket() as probe:
    probe.bind(('127.0.0.1', 0))
    port = probe.getsockname()[1]
base = f'http://localhost:{port}'
server = subprocess.Popen(
    [sys.executable, '-c', SERVER, str(port), TICKET], cwd=ROOT,
    env={**os.environ, 'PRODUCT_AI_ENABLED': '1', 'DATABASE_URL': url, 'JWT_SECRET': secrets.token_hex(32), 'FAMILY_BOOTSTRAP_ID': str(family),
         'FAMILY_INVITE_SHA256': hashlib.sha256(code.encode()).hexdigest(),
         'FAMILY_INVITE_EXPIRES_AT': str(time.time() + 3600)})
home = 'Tu casa, en orden.'


def opened(page):
    # A link opened in a tab that already shows the app reloads it: wait for that, not for the old page.
    expect(page).to_have_url(re.compile(r'^[^#]*$'))
    expect(page.get_by_role('heading', name=home)).to_be_visible()


try:
    for _ in range(100):
        try:
            urllib.request.urlopen(base + '/health', timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('UI_BROWSER_EXECUTABLE') or shutil.which('google-chrome')
                                    or shutil.which('chromium'), args=['--no-sandbox'])
        size = {'viewport': {'width': 390, 'height': 844}, 'device_scale_factor': 2, 'locale': 'es-ES'}
        errors = []

        def phone():
            context = browser.new_context(**size)
            context.on('page', lambda page: page.on('pageerror', lambda error: errors.append(str(error))))
            return context

        def shot(page, name):
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), name + ' overflows'
            page.screenshot(path=str(shots / f'family-access-{name}.png'))

        admin_phone = phone()
        admin = admin_phone.new_page()
        admin.goto(base)
        expect(admin.get_by_role('heading', name='Toca tu enlace para entrar')).to_be_visible()
        shot(admin, 'welcome')
        # Same tab: only the fragment changes.
        admin.goto(f'{base}/#invite={code}')
        opened(admin)
        admin.get_by_role('button', name='Perfil de mi familia').click()
        admin.get_by_label('Nombre de la persona').fill('Mamá')
        admin.get_by_role('button', name='Crear su enlace').click()
        expect(admin.get_by_role('heading', name='Enlace de Mamá')).to_be_visible()
        link = admin.locator('.access-link').inner_text()
        assert link.startswith(base + '/#invite=')
        expect(admin.get_by_text('Todavía no ha entrado')).to_be_visible()
        shot(admin, 'invite')

        ai = admin.get_by_label('Ayuda de la IA')
        expect(ai.get_by_text('Apagada. No sale ningún dato de vuestra casa.')).to_be_visible()
        ai.get_by_role('button', name='Leer antes de activar').click()
        expect(ai.get_by_text('Anthropic, la empresa de Claude', exact=False)).to_be_visible()
        ai.scroll_into_view_if_needed()
        shot(admin, 'ai-notice')
        ai.get_by_role('button', name='Activar para la familia').click()
        expect(ai.get_by_text('Activada para toda la familia.', exact=False)).to_be_visible()

        # See what would leave and take texts and names out.
        admin.get_by_role('button', name='Inicio', exact=True).click()
        admin.get_by_role('button', name='5 productos por reconocer').click()
        ask = admin.get_by_label('Pedir ayuda a la IA')
        ask.get_by_role('button', name='Ver qué se enviaría').click()
        expect(ask.get_by_text('Saldrían 4 textos y 2 nombres.')).to_be_visible()
        expect(ask.get_by_role('checkbox', name='SOCIO SINTETICO 12')).to_have_count(0)
        expect(ask.get_by_text('Puede tener un dato personal.')).to_be_visible()
        ask.get_by_role('checkbox', name='PARA PERSONA SINTETICA').uncheck()
        expect(ask.get_by_text('Saldrían 3 textos y 2 nombres.')).to_be_visible()
        ask.scroll_into_view_if_needed()
        ask.screenshot(path=str(shots / 'family-access-ai-preview.png'))
        shot(admin, 'ai-preview-page')
        ask.get_by_role('checkbox', name='PAN MOLDE').uncheck()
        expect(ask.get_by_role('checkbox', name='Pan de molde')).to_have_count(0)
        ask.get_by_role('checkbox', name='Leche entera').uncheck()
        expect(ask.get_by_text('Saldrían 2 textos y 0 nombres.')).to_be_visible()
        expect(ask.get_by_role('button')).to_have_text(['Enviar a la IA', 'Cerrar'])
        # Answering by hand makes what was shown out of date.
        admin.get_by_role('button', name='PAN MOLDE').click()
        admin.get_by_role('button', name='Pan de molde', exact=True).click()
        expect(ask.get_by_role('button')).to_have_text(['Ver qué se enviaría'])
        # Send, read the proposals and confirm one with a tap.
        ask.get_by_role('button', name='Ver qué se enviaría').click()
        ask.get_by_role('checkbox', name='PARA PERSONA SINTETICA').uncheck()
        ask.get_by_role('button', name='Enviar a la IA').click()
        expect(ask.get_by_text('La IA propone 1 producto. Míralo en la lista y decide tú. No sabe 1 texto.')).to_be_visible()
        admin.get_by_role('button', name='ZXQ RARO').click()
        expect(admin.get_by_text('La IA no sabe qué es. Dínoslo tú.')).to_be_visible()
        admin.get_by_role('button', name='LECHE ENT 6X1L').click()
        expect(admin.get_by_text('La IA cree que es Leche entera. Puede equivocarse.')).to_be_visible()
        admin.get_by_role('button', name='LECHE ENT 6X1L').scroll_into_view_if_needed()
        shot(admin, 'ai-proposal')
        admin.get_by_role('button', name='Sí, es este').click()
        expect(admin.get_by_text('«LECHE ENT 6X1L» queda guardado como Leche entera.')).to_be_visible()

        mum_phone = phone()
        mum = mum_phone.new_page()
        mum.goto(link)
        opened(mum)
        expect(mum.get_by_text('Hola, Mamá. Ya estás dentro.')).to_be_visible()
        shot(mum, 'entered')
        mum.reload()
        opened(mum)
        mum.close()
        mum = mum_phone.new_page()
        mum.goto(base)
        opened(mum)
        mum.goto(link)
        opened(mum)
        # A wrong link does not close a valid session.
        mum.goto(base + '/#invite=' + 'z' * 43)
        opened(mum)
        assert mum.evaluate('localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ""')
        mum.get_by_role('button', name='Perfil de mi familia').click()
        expect(mum.get_by_role('heading', name='Hola, Mamá')).to_be_visible()
        expect(mum.get_by_label('Nombre de la persona')).to_have_count(0)
        mum_ai = mum.get_by_label('Ayuda de la IA')
        mum_ai.get_by_role('button', name='Apagar la IA').click()
        expect(mum_ai.get_by_text('Solo puede activarla quien administra los accesos.')).to_be_visible()
        expect(mum_ai.get_by_role('button')).to_have_count(0)
        mum.get_by_role('button', name='Salir en este dispositivo').click()
        mum.get_by_role('button', name='Sí, salir').click()
        expect(mum.get_by_text('Has salido de este dispositivo.', exact=False)).to_be_visible()
        mum.goto(link)
        opened(mum)

        admin.reload()
        admin.get_by_role('button', name='Perfil de mi familia').click()
        expect(admin.get_by_text('Última vez:')).to_be_visible()

        # One shared link: each family creates its own home.
        homes = admin.get_by_label('Beta')
        homes.get_by_role('button', name='Crear enlace de la beta').click()
        expect(homes.get_by_role('heading', name='Enlace de la beta')).to_be_visible()
        beta_link = homes.locator('.access-link').inner_text()
        assert beta_link.startswith(base + '/#casa=')
        homes.scroll_into_view_if_needed()
        shot(admin, 'beta-link')
        owner_phone = phone()
        owner = owner_phone.new_page()
        owner.goto(beta_link)
        expect(owner.get_by_role('heading', name='Crea tu casa')).to_be_visible()
        shot(owner, 'create-home-empty')
        owner.get_by_label('¿Cómo te llamas?').fill('Persona de prueba')
        owner.get_by_label('¿Cómo se llama tu casa?').fill('Casa de prueba')
        shot(owner, 'create-home')
        owner.get_by_role('button', name='Crear mi casa').click()
        expect(owner.get_by_role('heading', name='Tu casa está lista')).to_be_visible()
        owner_link = owner.locator('.access-link').inner_text()
        shot(owner, 'home-link')
        owner.get_by_role('button', name='Entrar en mi casa').click()
        opened(owner)
        expect(owner.get_by_text('Tu casa ya está creada.')).to_be_visible()
        shot(owner, 'home-ready')
        # The shared link brings them back to their home, not to a second registration.
        owner.goto(beta_link)
        opened(owner)
        # Their own link works on another phone.
        second = phone().new_page()
        second.goto(owner_link)
        opened(second)
        owner.get_by_role('button', name='Perfil de mi familia').click()
        expect(owner.get_by_label('Beta')).to_have_count(0)
        expect(owner.get_by_text('Administras esta casa')).to_be_visible()
        expect(owner.get_by_text('Mamá')).to_have_count(0)
        owner.get_by_label('Nombre de la persona').fill('Cuñada')
        owner.get_by_role('button', name='Crear su enlace').click()
        partner_link = owner.locator('.access-link').inner_text()
        shot(owner, 'home-owner')
        partner = phone().new_page()
        partner.goto(partner_link)
        opened(partner)
        admin.reload()
        admin.get_by_role('button', name='Perfil de mi familia').click()
        expect(homes.get_by_text('La lleva Persona de prueba. Última vez:')).to_be_visible()
        expect(admin.get_by_text('Cuñada')).to_have_count(0)
        homes.get_by_role('button', name='Quitar acceso a Casa de prueba').click()
        homes.get_by_role('button', name='Sí, quitar el acceso').click()
        expect(homes.get_by_text('Nadie de «Casa de prueba» puede entrar.', exact=False)).to_be_visible()
        for page in (owner, second, partner):
            page.reload()
            expect(page.get_by_role('heading', name='Toca tu enlace para entrar')).to_be_visible()
        homes.get_by_role('button', name='Nuevo enlace para Casa de prueba').click()
        expect(homes.get_by_role('heading', name='Enlace de «Casa de prueba»')).to_be_visible()
        owner.goto(homes.locator('.access-link').inner_text())
        opened(owner)
        owner.get_by_role('button', name='Perfil de mi familia').click()
        owner.get_by_role('button', name='Crear mi enlace personal').click()
        expect(owner.get_by_role('heading', name='Tu enlace personal')).to_be_visible()
        # A misread amount is corrected, a repeated receipt is announced and a wrong one is deleted.
        def photograph(page):
            page.get_by_role('button', name='Cámara', exact=True).click()
            page.get_by_label('Fotografiar o seleccionar ticket').set_input_files(
                {'name': 'synthetic.png', 'mimeType': 'image/png', 'buffer': photo.getvalue()})
            expect(page.get_by_text('No hemos podido leer el importe.')).to_be_visible()
            shot(page, 'ticket-correct')
            page.get_by_label('Importe (€)').fill('3,30')
            expect(page.get_by_text('Los productos y el total cuadran.')).to_be_visible()
            page.get_by_role('button', name='Guardar ticket').click()

        photograph(owner)
        expect(owner.get_by_role('heading', name='Ticket guardado', exact=True)).to_be_visible()
        photograph(owner)
        expect(owner.get_by_text('Puede que ya lo tengas guardado.')).to_be_visible()
        owner.get_by_label('Ticket repetido').scroll_into_view_if_needed()
        shot(owner, 'ticket-repeated')
        owner.get_by_role('button', name='Es otra compra, guardar').click()
        expect(owner.get_by_role('heading', name='Ticket guardado', exact=True)).to_be_visible()
        # Any other store by hand.
        owner.get_by_role('button', name='Apuntar a mano').click()
        owner.get_by_label('Tienda').select_option('dia')
        owner.get_by_label('Producto', exact=True).fill('Naranjas sintéticas')
        owner.get_by_label('Importe (€)').fill('4.40')
        owner.get_by_role('button', name='Usar 4,40').click()
        owner.get_by_role('button', name='Guardar ticket').click()
        expect(owner.get_by_role('heading', name='Ticket guardado', exact=True)).to_be_visible()
        owner.get_by_role('button', name='Inicio', exact=True).click()
        spent = owner.locator('.spending-card')
        expect(spent.get_by_text('15,00')).to_be_visible()
        wrong = owner.locator('.receipt-row', has_text='5,30').first
        wrong.locator('summary').click()
        wrong.get_by_role('button', name='Borrar este ticket').click()
        wrong.scroll_into_view_if_needed()
        shot(owner, 'ticket-delete')
        wrong.get_by_role('button', name='Sí, borrar ticket').click()
        expect(spent.get_by_text('9,70')).to_be_visible()
        expect(spent.get_by_text('2 tickets confirmados')).to_be_visible()
        # Turned off, the shared link creates nothing else.
        homes.get_by_role('button', name='Apagar enlace').click()
        expect(homes.get_by_text('El enlace de la beta está apagado.', exact=False)).to_be_visible()
        late = phone().new_page()
        late.goto(beta_link)
        expect(late.get_by_text('Este enlace ya no sirve para crear casas.', exact=False)).to_be_visible()
        admin.get_by_role('button', name='Quitar acceso a Mamá').click()
        shot(admin, 'remove')
        admin.get_by_role('button', name='Sí, quitar a Mamá').click()
        expect(admin.get_by_text('Mamá ya no puede entrar.')).to_be_visible()
        mum.reload()
        expect(mum.get_by_role('heading', name='Toca tu enlace para entrar')).to_be_visible()
        mum.goto(link)
        expect(mum.get_by_text('Este enlace ya no funciona. Pide otro a quien te invitó.')).to_be_visible()
        shot(mum, 'revoked')

        # Without connection the app must not say that access was lost.
        mum_phone.route('**/api/v1/access/**', lambda route: route.abort())
        mum.goto(base + '/?offline')
        expect(mum.get_by_role('button', name='Reintentar')).to_be_visible()
        assert not errors, errors
        browser.close()
finally:
    server.terminate()
    server.wait(10)
    engine.dispose()
    folder.cleanup()
print('PASS: correct, enter by hand, warn about and delete receipts; enter, stay after reload, reuse the link, leave, invite, revoke, separate homes, decide about AI, preview, send to a local double and confirm in a real browser')
