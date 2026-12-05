import sys, requests, re
tok = open('/tmp/subtok').read().split()[0]
H = {'Authorization': 'Bearer ' + tok}
spec = requests.get('http://localhost:8001/openapi.json').json()
subs = {'course_id': 'cours-al-kindi', 'cursus_id': 'cursus-falsafa', 'scholar_id': 'sch-sebti', 'audio_id': 'aud_cours-al-kindi-ep01',
        'article_id': 'mondeen-1', 'id': 'cours-al-kindi'}
bad = []
for path, ops in spec['paths'].items():
    if 'get' not in ops or any(t in path for t in ('/admin', 'webhook', 'stream', 'image', 'og-', 'download', 'proxy', '/api/site')):
        continue
    url = re.sub(r'\{(\w+)(:path)?\}', lambda m: subs.get(m.group(1), 'x'), path)
    try:
        r = requests.get('http://localhost:8001' + url, headers=H, timeout=15)
        if r.status_code >= 500:
            bad.append((url, r.status_code))
    except Exception as e:
        bad.append((url, str(e)[:60]))
print(len(spec['paths']), 'paths; 5xx:', bad, flush=True)
