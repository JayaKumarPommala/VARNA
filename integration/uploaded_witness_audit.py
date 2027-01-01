"""Private supplied PDFs: publish only checksums, locators and exact alignment counts."""
import re, sys, subprocess, unicodedata, json
from pathlib import Path
from integration.varna_locus import LocusIndex,digest,ROOT
from integration.knowledge_index import canonical_json
from collections import Counter
ACC={chr(x) for x in [0x951,0x952,0x953,0x954]}
def projection(s):
    # Only editorial punctuation, whitespace and explicit accent marks drop.
    return ''.join(c for c in unicodedata.normalize('NFC',s) if c not in ACC and not c.isspace() and c not in ',;।॥-')
def audit(upload):
    files=[]
    for f in sorted(upload.glob('*.pdf')):
        info=subprocess.check_output(['pdfinfo',str(f)],text=True)
        n=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1])
        files.append(dict(name=f.name,sha256=digest(f.read_bytes()),pages=n))
    b=next(f for f in upload.glob('bri.pdf'))
    text=subprocess.check_output(['pdftotext',str(b),'-'],text=True)
    paragraphs=[];cur=None;ch='';section=''
    for page,p in enumerate(text.split('\f'),1):
        if page==1:continue
        for line in p.splitlines():
            line=line.strip()
            if re.match(r'^ch\d+',line):
                if '=' in line:section=line
                else:ch=line
                continue
            if re.fullmatch(r'p(?:MK|M|K)\d+(?:/[mk]\d+)?',line,re.I):
                if cur:paragraphs.append(cur)
                cur=dict(label=line,chapter=ch,section=section,page=page,last_page=page,text='')
                continue
            if not cur or not line or line in ('बृहदारण्यकोपनिषत्सस्वरा','sanskritdocuments.org','bri.pdf') or line.isdigit():continue
            # Skip Roman editorial text; preserve original native characters only.
            if not any('\u0900'<=c<='\u097f' for c in line):continue
            if any(c.isascii() and c.isalpha() for c in line):continue
            cur['text']+=line+'\n';cur['last_page']=page
    if cur:paragraphs.append(cur)
    work=LocusIndex().work('brihadaranyaka')
    by= {}
    for p in paragraphs:
        k=projection(p['text'])
        if k:by.setdefault(k,[]).append(p)
    matches=[]
    for r in work['records']:
        target=re.sub(r'\s*॥?\s*बृह\..*$', '',r['projection'])
        k=projection(target)
        if len(k)<10:continue
        options=by.get(k,[])
        if len(options)!=1:continue
        p=options[0];a=sum(c in ACC for c in p['text'])
        matches.append(dict(record=r['n'],source_ref=r['ref'],native_paragraph=p['label'],section=p['section'],pdf_pages=[p['page'],p['last_page']],accent_character_count=a))
    data=dict(version=1,files=files,source_scope='user-supplied source audit; no transcription republished',bri=dict(records=len(work['records']),source_paragraphs=len(paragraphs),unique_exact_paragraph_matches=len(matches),extracted_accent_characters=sum(c in ACC for c in text),matches=matches),madras=dict(edition='Madras University Sanskrit Series 5, 1934',verified=[['IV.110',219,223],['IV.115',221,225],['IV.163',243,247],['IV.164',244,248],['VIII.23–24',316,320],['VIII.35',321,325]]),taittiriya=dict(verified=[['XXI.12',389,278],['XXI.15 discussion',391,279]],gap='Printed p.390 is absent between PDF pages 278 and 279; XXI.14 Sanskrit commentary cannot be verified from these pages.'),rg=dict(verified=['digital commentary 3.29: caturṇāmeva yamānāṃ','digital commentary 3.30: spirant-derived stop exception'],scope='Digital transcription, not independent printed facsimile'),kashika='Image-only scan; no Sanskrit OCR validated',adyar='Byte-identical to pinned combined scan; no new verified transcription')
    out=ROOT/'reader/knowledge/uploaded-witnesses.json';out.write_bytes(canonical_json(data));print(json.dumps(data['bri'],ensure_ascii=False)[:1000])
if __name__=='__main__':audit(Path(sys.argv[1]))
