import json
import logging
import os
import urllib.request

from django.conf import settings
from django.core.mail import send_mail
from django.http import FileResponse, HttpResponseRedirect, JsonResponse
from django.views.decorators.csrf import csrf_exempt

log = logging.getLogger(__name__)
SITE_DIR = os.path.join(settings.BASE_DIR, 'site')
FIELDS = ('name', 'email', 'brand', 'parts', 'ship')


def index(request):
    """The home page of the website in /site (WhiteNoise normally answers first)."""
    return FileResponse(open(os.path.join(SITE_DIR, 'index.html'), 'rb'), content_type='text/html; charset=utf-8')


def _save_to_supabase(data):
    url, key = os.environ.get('SUPABASE_URL'), os.environ.get('SUPABASE_KEY')
    if not (url and key):
        return False
    headers = {'apikey': key, 'Content-Type': 'application/json', 'Prefer': 'return=minimal'}
    if not key.startswith('sb_'):
        headers['Authorization'] = f'Bearer {key}'
    req = urllib.request.Request(url.rstrip('/') + '/rest/v1/quote_requests',
                                 data=json.dumps(data).encode(), headers=headers, method='POST')
    urllib.request.urlopen(req, timeout=8)
    return True


def _email(data):
    if not settings.EMAIL_HOST:
        return False
    body = '\n'.join(f'{k.title()}: {data[k]}' for k in FIELDS)
    send_mail(subject=f"Quote request from {data['name'] or data['email']}", message=body,
              from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[settings.QUOTE_TO_EMAIL])
    return True


@csrf_exempt
def contact(request):
    """The quote form on every page posts here."""
    if request.method != 'POST':
        return HttpResponseRedirect('/#quote')
    if request.POST.get('website'):          # the hidden field only bots fill in
        return JsonResponse({'ok': True})
    data = {k: (request.POST.get(k) or '').strip()[:5000] for k in FIELDS}
    # the old form's fields, in case a cached copy of the old page posts
    if not data['parts'] and request.POST.get('message'):
        data['parts'] = request.POST.get('message', '')[:5000]
    if not data['email'] or not data['parts']:
        return JsonResponse({'ok': False, 'error': 'Email and part numbers are required.'}, status=400)

    log.warning('Quote request: %s', json.dumps(data))   # always kept in the Render logs
    kept = False
    for step in (_save_to_supabase, _email):
        try:
            kept = step(data) or kept
        except Exception:
            log.exception('Quote request: %s failed', step.__name__)
    if not kept and (os.environ.get('SUPABASE_URL') or settings.EMAIL_HOST):
        return JsonResponse({'ok': False, 'error': 'Could not be saved. Please email sales@asma-tek.com.'}, status=502)

    if 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({'ok': True})
    return HttpResponseRedirect('/?sent=1#quote')
