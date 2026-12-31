"""Optional differential check against indic-transliteration (not a dependency).
Run separately from the zero-dependency suite, with version 2.7.6 installed.
"""
import json, unicodedata, importlib.metadata
from reference.adapters import ingest,render,CodecError
from indic_transliteration import sanscript as S
MAPPING={'iast':'iast','iso15919':'iso','itrans':'itrans','hk':'hk','slp1':'slp1','wx':'wx','velthuis':'velthuis','devanagari':'devanagari','bengali':'bengali','gujarati':'gujarati','gurmukhi':'gurmukhi','odia':'oriya','telugu':'telugu','kannada':'kannada','malayalam':'malayalam','tamil':'tamil','grantha':'grantha','sharada':'sharada','brahmi':'brahmi','siddham':'siddham','nandinagari':'nandinagari','newa':'newa','tirhuta':'tirhuta_maithili'}
WORDS=['राम','अग्निम्','धर्मः','कृष्ण','विद्या','संस्कृतम्']
def main():
    rows=[]
    for f,o in MAPPING.items():
        for word in WORDS:
            b=ingest(word,'devanagari')
            external=S.transliterate(word,S.DEVANAGARI,o)
            try: own=render(b,f); status='match' if unicodedata.normalize('NFC',own)==unicodedata.normalize('NFC',external) else 'different'
            except CodecError as e: own=None; status='blocked'
            rows.append(dict(format=f,source=word,reference=own,oracle=external,status=status))
    result={'oracle_version':importlib.metadata.version('indic-transliteration'),'rows':rows,'counts':{k:sum(r['status']==k for r in rows) for k in ('match','different','blocked')}}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    assert result['counts']=={'match':129,'different':0,'blocked':9}
if __name__=='__main__': main()
