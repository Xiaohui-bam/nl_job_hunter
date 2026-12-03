import json, os, re, hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlparse
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'

def read(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))

def discover(query, location, demo=False, limit=100, country='Netherlands'):
    from jobspy import scrape_jobs
    queries = [q.strip() for q in query.split('|') if q.strip()]
    unique = {}
    for term in queries:
        frame = scrape_jobs(site_name=['glassdoor'], search_term=term,
                            location=location, results_wanted=limit, hours_old=24,
                            country_indeed=country, fetch_description=True)
        errors = frame.attrs.get('errors', {})
        if errors:
            raise RuntimeError(f'JobSpy source errors: {errors}. Retry later.')
        rows = json.loads(frame.to_json(orient='records', date_format='iso'))
        print(f'Glassdoor: {term}: {len(rows)} returned', flush=True)
        for row in rows:
            job = normalize_job(row)
            key = identity(job)
            if key not in unique or len(job['description']) > len(unique[key]['description']):
                unique[key] = job
        if not rows:
            print('No listings returned; this may indicate no matches or a source failure.', flush=True)
    return list(unique.values())


def normalize_job(row):
    url = row.get('job_url')
    return {**row, 'url': url, 'description': row.get('description') or '',
            'description_source_url': url, 'posting_source_url': url,
            'posting_evidence': 'Glassdoor search filtered by JobSpy hours_old=24; exact posting time not independently verified',
            'freshness_hours_filter': 24,
            'description_status': 'retrieved' if row.get('description') else 'missing'}


def is_glassdoor_url(url):
    if not isinstance(url,str): return False
    p = urlparse(url)
    host = p.hostname or ''
    return p.scheme == 'https' and bool(re.fullmatch(r'(?:[a-z0-9-]+\.)*glassdoor\.(?:com|nl|co\.uk|de|fr|ca|com\.au|ie|es|it|ch|be|at|co\.in|sg|com\.br|com\.mx)', host))

def score(profile, job, extracted):
    description = job.get('description','').lower()
    skills = profile['skills']
    matched = [s for s in skills if re.search(r'(?<!\w)'+re.escape(s.lower())+r'(?!\w)',description)]
    required = extracted.get('required_skills', [])
    covered = [s for s in required if s.casefold() in {x.casefold() for x in skills}]
    skill_score = len(covered)/len(required) if required else min(len(matched)/3,1)
    location = any(x.lower() in (job.get('location') or '').lower() for x in profile['preferred_locations'])
    title = any(x.lower() in (job.get('title') or '').lower() for x in profile['target_roles'])
    return {'score':round(100*(.6*skill_score+.2*location+.2*title),2),'matched_keywords':matched,'covered_required_skills':covered}

def identity(job):
    if is_glassdoor_url(job.get('url')):
        from urllib.parse import parse_qs
        params = parse_qs(urlparse(job['url']).query)
        ident = (params.get('jobListingId') or params.get('jl') or [job.get('id')])[0]
        if ident: return 'glassdoor:' + str(ident).removeprefix('gd-')
    raw = '|'.join(str(job.get(k) or '').strip().casefold() for k in ('company','title','location'))
    return hashlib.sha256(raw.encode()).hexdigest()

def save(job, extracted, deterministic, semantic, demo=False):
    path = DATA / ('demo_results.json' if demo else 'glassdoor_results.json')
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    key = identity(job)
    value = float(semantic['score'])
    if not 0 <= value <= 100: raise ValueError('Semantic score must be 0–100')
    record = {'key':key,'job':job,'extracted':extracted,'deterministic':deterministic,'semantic':semantic,'final_score':round(.6*deterministic['score']+.4*value,2)}
    rows = [r for r in rows if r['key'] != key]
    rows.append(record)
    rows.sort(key=lambda r:r['final_score'],reverse=True)
    tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding="utf-8"); tmp.replace(path)
    return record


def validate_live_job(job, now=None):
    if not is_glassdoor_url(job.get('url')):
        return 'Not a Glassdoor listing'
    if job.get('freshness_hours_filter') != 24:
        return 'Missing 24-hour source filter'
    description = job.get('description')
    if job.get('description_status') != 'retrieved' or not isinstance(description,str) or len(description.split()) < 80 or re.search(r'\[partial|search.result snippet only', description, re.I):
        return 'Incomplete or missing description'
    return None


def export_top(records, demo=False):
    import csv
    ranked = sorted(records, key=lambda r: (-r['final_score'], r['key']))[:10]
    prefix = 'demo_top10' if demo else 'top10'
    (DATA / (prefix+'.json')).write_text(json.dumps(ranked,indent=2,ensure_ascii=False),encoding='utf-8')
    with (DATA / (prefix+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['rank','title','company','location','score','url','date_posted','rationale'])
        for i,r in enumerate(ranked,1):
            j=r['job']; writer.writerow([i,j.get('title'),j.get('company'),j.get('location'),r['final_score'],j.get('url'),j.get('date_posted'),r['semantic'].get('rationale')])
    return ranked
