#!/usr/bin/env python3
"""Build the OpenMemb static site from an INSPIRE-style BibTeX export."""
import argparse, json, re
from pathlib import Path
from html import escape as h
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
GROUP = 'SO(tH) OpenMemb Group'
MOTTO = 'Towards the large-N limit, one year at a time.'

def parse_bib(text):
    # Balanced braces and quoted values, including nested LaTeX groups.
    entries = {}
    for m in re.finditer(r'@\w+\s*\{\s*([^,\s]+)\s*,', text):
        i = m.end(); fields = {}
        while i < len(text):
            f = re.match(r'\s*,?\s*(\w+)\s*=\s*', text[i:])
            if not f: break
            i += f.end(); start = i; opening = text[i]
            if opening in '{"':
                i += 1; start = i; depth = 0
                while i < len(text):
                    c = text[i]
                    if c == '\\': i += 2; continue
                    if c == '}' and depth == 0 and opening == '{': break
                    if c == '"' and depth == 0 and opening == '"': break
                    if c == '{': depth += 1
                    elif c == '}': depth -= 1
                    i += 1
                value = text[start:i]; i += 1
            else:
                while i < len(text) and text[i] not in ',}\n': i += 1
                value = text[start:i].strip()
            fields[f[1].lower()] = value
        entries[m[1]] = fields
    return entries

def clean(s):
    import unicodedata
    accents = {'"':'\u0308', "'":'\u0301', '`':'\u0300', '^':'\u0302', '~':'\u0303'}
    s = re.sub(r'\\(["\'`^~])\s*\{?([A-Za-z])\}?', lambda m: unicodedata.normalize('NFC',m[2]+accents[m[1]]), s)
    return s.replace('{','').replace('}','').replace('---','—').replace('--','–').strip()

def authors(s):
    return ', '.join(' '.join(reversed(a.split(', ',1))) if ', ' in a else a for a in clean(s).split(' and '))

def article(key, e, n, j):
    e = {k:clean(v) for k,v in e.items()}
    links = [('INSPIRE','https://inspirehep.net/literature?q='+quote('texkeys:'+key,safe=''))]
    if e.get('eprint') and e.get('archiveprefix','arXiv').lower()=='arxiv':
        links.append(('arXiv:'+e['eprint'],'https://arxiv.org/abs/'+e['eprint']))
    doi = e.get('doi','').removeprefix('https://doi.org/')
    url = e.get('url','')
    z = re.search(r'(?:10\.5281/zenodo\.|zenodo\.org/(?:records?|record)/)(\d+)',doi+' '+url)
    if z:
        links.append(('Zenodo','https://zenodo.org/records/'+z[1]))
        if not doi: doi = '10.5281/zenodo.'+z[1]
    if doi: links.append(('DOI','https://doi.org/'+doi))
    if url.startswith(('https://','http://')) and not z and url not in [v for _,v in links]: links.append(('Link',url))
    pub = ' · '.join(e[k] for k in ('journal','year','volume','number','pages') if e.get(k)) if e.get('journal') else ' · '.join(filter(None,['Preprint',e.get('year')]))
    return f'<article><div class="number">SO{n}-tH-OpenMemb-{j:02d}</div><h2>{h(e["title"])}</h2><p class="authors">{h(authors(e["author"]))}</p><p class="publication">{h(pub)}</p><div class="links">'+''.join(f'<a href="{h(u,quote=True)}">{h(t)}</a>' for t,u in links)+'</div></article>'

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('bib',type=Path); p.add_argument('--config',type=Path,default=ROOT/'series.json'); p.add_argument('--out',type=Path,default=ROOT); a=p.parse_args()
    entries=parse_bib(a.bib.read_text(encoding='utf-8-sig')); cfg=json.loads(a.config.read_text()); volumes=sorted(cfg['volumes'],key=lambda v:v['n']); seen=set(); pages={}
    def page(title, active, body):
        nav=''.join(f'<a href="{url}"'+(' aria-current="page"' if active==url else '')+f'>{label}</a>' for url,label in [('index.html','Home')]+[(f'so{v["n"]}.html',f'SO({v["n"]})') for v in volumes])
        return f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{h(title)} | {GROUP}</title><link rel="stylesheet" href="style.css"></head><body><header><div class="shell top"><a class="brand" href="index.html">{GROUP}</a><nav aria-label="Main navigation">{nav}</nav></div></header><main class="shell">{body}</main><footer class="shell">{GROUP} <span>·</span> {MOTTO}</footer></body></html>\n'
    cards=[]
    for v in volumes:
        n=v['n']; fn=f'so{n}.html'; papers=[]
        if fn in pages: p.error(f'Duplicate volume {n}')
        for j,key in enumerate(v['papers'],1):
            if key in seen: p.error(f'Duplicate paper: {key}')
            if key not in entries: p.error(f'Missing BibTeX key: {key}')
            seen.add(key); e=dict(cfg.get('fallbacks',{}).get(key,{})); e.update(entries[key]); papers.append(article(key,e,n,j))
        count=len(papers); title=h(v['title']); desc=h(v.get('description',''))
        pages[fn]=page(f'SO({n})',fn,f'<div class="hero"><div class="eyebrow">Preprint series / N = {n}</div><h1>SO({n})</h1><h2>{title}</h2><p>{desc}</p><p class="meta">{count} papers · SO({n}) tH-OpenMemb Group Meeting</p></div><section aria-label="Publications">'+ '\n'.join(papers)+'</section>')
        cards.append(f'<a class="volume" href="{fn}"><span class="eyebrow">Volume {n} · {count} papers</span><strong>SO({n})</strong><span>{title}</span><span class="arrow">View publications →</span></a>')
    body=f'<div class="hero"><div class="eyebrow">Research group · Quantum resonance</div><h1>SO(tH)<br>OpenMemb Group</h1><p class="motto">{MOTTO}</p><p>We are a research group exploring the analytic and spectral structures of quantum resonances across nuclear physics, quantum field theory, mathematical physics, and gravitation.</p><p>Our research interests include exact WKB analysis, complex scaling, non-self-adjoint spectral theory, exceptional points, black-hole spectroscopy, and phenomenological applications beyond general relativity.</p></div><section><h2>Preprint series</h2><p>Our preprint series is organized by the dimension parameter N, which increases annually and is independent of the calendar year. Currently at N = {cfg.get("current_n",volumes[-1]["n"])}.</p><div class="volumes">'+''.join(cards)+'</div></section><section class="members"><h2>Members</h2><p>Shoya Ogawa · Takuya Hirose · Okuto Morikawa</p></section>'
    pages['index.html']=page('Home','index.html',body); a.out.mkdir(parents=True,exist_ok=True)
    for fn,content in pages.items(): (a.out/fn).write_text(content,encoding='utf-8')
    if (ROOT/'style.css').resolve() != (a.out/'style.css').resolve(): (a.out/'style.css').write_bytes((ROOT/'style.css').read_bytes())
    print(f'Built {len(pages)} pages, {len(seen)} papers; {len(entries)-len(seen)} unselected entries ignored.')
if __name__=='__main__': main()
