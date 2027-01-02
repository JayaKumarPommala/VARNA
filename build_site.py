#!/usr/bin/env python3
"""Build all static documentation into index.html. Requires Pandoc."""
from pathlib import Path
import re, html, subprocess, hashlib
ROOT=Path(__file__).resolve().parent
docs=ROOT/'docs'
files=[
("candidate","Candidate specification","VARNA_v0.2_Candidate_Specification.md"),
("review","Design review","VARNA_v0.2_Design_Review.md"),
("audit","Validation & phonetic audit","VARNA_v0.2_Validation_and_Phonetic_Audit.md"),
("v01","Historical draft v0.1","VARNA_Binary_Encoding_v0.1.md"),
("reference","Reference codec & tests","VARNA_v0.2_Reference_Codec.md"),
("adapters","Script & Vedic adapters","VARNA_v0.2_Adapter_Specification.md"),
("gate1","Śākhā evidence matrix","VARNA_v0.2_Gate1_Evidence_Register.md"),
("compiled","Compiled codec & benchmarks","VARNA_v0.2_Compiled_Codec.md"),
("rc2","RC2 release-gate report","VARNA_v0.2_RC2_Closure.md"),
("integration","Engine integration & master TLV registry","VARNA_v0.2_Engine_Integration.md"),
("corpus","Corpus resolution audit","VARNA_v0.2_Corpus_Resolution_Audit.md"),
("notation","Praṇava & Vedic nasal notation","VARNA_v0.2_Notation_Audit.md"),
("residual","Residual markers & pluta audit","VARNA_v0.2_Residual_Audit.md"),
("final-evidence","Final residual evidence audit","VARNA_v0.2_Final_Evidence_Audit.md"),
("locus","108 Upaniṣads reader & locus research","VARNA_v0.2_Upanishad_Reader.md"),
("commentaries","108 Upaniṣads commentary register","VARNA_v0.2_Upanishad_Commentary_Register.md"),
("slices","Edition-scoped reading slices","VARNA_v0.2_Locus_Slices.md"),
("knowledge","Morphology, semantics & knowledge graph","VARNA_v0.2_Knowledge_Index.md"),
("expansion","Expanded grammar & Sanskrit commentaries","VARNA_v0.2_Knowledge_Expansion.md"),
("attested","Attested morphology & recursive compounds","VARNA_v0.2_Attested_Analysis.md"),
("source-checklist","Commentary source verification","VARNA_v0.2_Commentary_Source_Checklist.md"),
("recursive-tests","Recursive splitter regression","VARNA_v0.2_Recursive_Splitter_Regression.md"),
("recitation","VRC Engine · pāṭha, chandas & accents","VARNA_v0.2_Recitation.md"),
("srutisvara","Śrutisvara · Śikṣā & phonetic realization","VARNA_v0.2_Srutisvara.md"),
("production","Production hardening & release gates","VARNA_v0.2_Production_Hardening.md")]
candidate_ids=['core','evidence','nasal','framing','validation','release']
candidate_labels=['6-bit core & grammar','Original Sanskrit evidence','Yama & Nāsikya','Container & extensions','Validation & vectors','Release gates']
def render(md):
    result=subprocess.run(['pandoc','--from=gfm','--to=html','--wrap=none','--no-highlight'],input=md,text=True,capture_output=True,check=True)
    rendered = re.sub(r'href="(?:\.\./)?((?:reference|tests|compiled|integration|reader|vrc_engine)/[^"]+)"', r'href="\1"', result.stdout).replace('href="vrc-stress-results.json"', 'href="docs/vrc-stress-results.json"').replace('href="vrc-corpus-results.json"', 'href="docs/vrc-corpus-results.json"').replace('href="VARNA_v0.2_Reference_Codec.md"', 'href="#reference"').replace('href="VARNA_v0.2_Adapter_Specification.md"', 'href="#adapters"').replace('href="VARNA_v0.2_Gate1_Evidence_Register.md"', 'href="#gate1"').replace('href="gate1-evidence.json"', 'href="docs/gate1-evidence.json"').replace('href="rc2-registry.json"', 'href="docs/rc2-registry.json"').replace('href="VARNA_v0.2_RC2_Closure.md"','href="#rc2"').replace('href="VARNA_v0.2_Engine_Integration.md"','href="#integration"').replace('href="VARNA_v0.2_Corpus_Resolution_Audit.md"','href="#corpus"').replace('href="VARNA_v0.2_Notation_Audit.md"','href="#notation"').replace('href="VARNA_v0.2_Residual_Audit.md"','href="#residual"').replace('href="VARNA_v0.2_Final_Evidence_Audit.md"','href="#final-evidence"').replace('href="VARNA_v0.2_Upanishad_Commentary_Register.md"','href="#commentaries"').replace('href="VARNA_v0.2_Locus_Slices.md"','href="#slices"').replace('href="VARNA_v0.2_Recursive_Splitter_Regression.md"','href="#recursive-tests"').replace('href="VARNA_v0.2_Commentary_Source_Checklist.md"','href="#source-checklist"')
    # Bare relative filenames in Markdown are relative to docs/, not the
    # generated root index. Keep mapped section links and external URLs intact.
    def doc_link(match):
        name,fragment=match.group(1),match.group(2) or ''
        return f'href="docs/{name}{fragment}"' if (docs/name).is_file() else match.group(0)
    return re.sub(r'href="([^/#?:"]+)(#[^"]*)?"',doc_link,rendered)
def esc(s): return html.escape(s,quote=True)
pages=[]
menus=[]
def page(id,title,body,source=None):
    link=f'<p class="source"><a href="docs/{source}" download>Download original Markdown ↓</a></p>' if source else ''
    pages.append(f'<section id="{id}" class="page" data-title="{esc(title)}" tabindex="-1">{link}{body}</section>')
overview='''<div class="hero"><div class="hero-copy"><div class="eyebrow">Sanskrit phonetic encoding · Research candidate 0.2</div><h1>VARṆA <span lang="sa">वर्ण</span></h1><p>One compact binary representation for Sanskrit, with a separate Vedic recitation layer. Preserve the phonetic text, school-specific distinctions and original source without making any script or ASCII encoding the computational core.</p></div><div class="wordmark" aria-hidden="true">व</div></div>
<div class="callout"><strong>Candidate, not a frozen standard.</strong><span>v0.2 is wire-incompatible with v0.1. The Python reference and independent C++ codec are implemented and differentially tested. The provisional adapter supports 25 format entries. RC2 adds origin and accent-state metadata, archival identities, and a broader corpus check. Full script and scholarly conformance remain outstanding.</span></div>
<div class="metrics"><a class="metric" href="#core"><b>6</b><span>Bits per native segment</span></a><a class="metric" href="#core"><b>64</b><span>Native IDs unchanged</span></a><a class="metric" href="#nasal"><b>20</b><span>Ordinary Yama realizations</span></a><a class="metric" href="#validation"><b>22/22</b><span>Error statuses tested</span></a></div>
<h2>Explore the specification</h2><div class="cards">
<a class="card" href="#core"><h3>Canonical alphabet</h3><p>Vargas, vowels, Māheśvara positions and pratyāhāra masks.</p><span>Read the core →</span></a>
<a class="card" href="#evidence"><h3>Original Sanskrit</h3><p>Śikṣā and Prātiśākhya evidence, with commentary and limits recorded separately.</p><span>Read the evidence →</span></a>
<a class="card" href="#nasal"><h3>Yama and Nāsikya</h3><p>Four Yama classes, five places, and śākhā-scoped realizations.</p><span>Explore the model →</span></a>
<a class="card" href="#framing"><h3>Wire format</h3><p>6-bit packing, CRC-32C framing, rational durations and mandatory TLVs.</p><span>Read the layout →</span></a>
<a class="card" href="#validation"><h3>Conformance</h3><p>Validation precedence, test vectors, and explicit distinctions between proposed and executed checks.</p><span>Inspect vectors →</span></a>
<a class="card" href="#reference"><h3>Reference encoder & validator</h3><p>20 Yama coordinates, 100 stop/nasal cases, 22 error statuses and runnable Python reference.</p><span>Read test results →</span></a>
<a class="card" href="#adapters"><h3>Script and Vedic adapters</h3><p>25 formats, 625 common-word ordered pairs and 361 explicit Vedic-bar pairs; exact Archive recovery.</p><span>Explore adapter coverage →</span></a>
<a class="card" href="#gate1"><h3>Śākhā evidence matrix</h3><p>52 rule rows, Sanskrit and commentary witnesses, and exact unresolved gates.</p><span>Inspect Gate 1 →</span></a>
<a class="card" href="#compiled"><h3>Compiled codec &amp; benchmarks</h3><p>Independent native encoding, validation, exact byte checks and Python performance comparison.</p><span>Read results →</span></a>
<a class="card" href="#rc2"><h3>RC2 release gates</h3><p>Derivation origin, accent-state metadata, named textual pitch rank, archive identities, and corpus results.</p><span>Read status →</span></a>
<a class="card" href="#integration"><h3>Engine integration &amp; master TLV registry</h3><p>BitEngine numeric views, native Pāṇini masks, Sanskrit search and unchanged Khagola payloads.</p><span>Explore engine integration →</span></a>
<a class="card" href="#corpus"><h3>Corpus resolution audit</h3><p>18,709 original barriers classified and indexed by exact glyph, with a complete positional ledger.</p><span>Read corpus audit →</span></a>
<a class="card" href="#notation"><h3>Praṇava &amp; Vedic nasal notation</h3><p>1,218 sign contexts, source evidence, and separate notation search without phonetic guesses.</p><span>Read notation audit →</span></a>
<a class="card" href="#residual"><h3>Residual markers &amp; pluta audit</h3><p>681 final markers, 380 additional structural roles and 22 source-backed duration annotations.</p><span>Read residual audit →</span></a>
<a class="card" href="#final-evidence"><h3>Final residual evidence audit</h3><p>All 1,557 positions classified, 42 contextual vocalic-ṛ collations, 34 verified durations, and two parallel kampa readings.</p><span>Read final evidence →</span></a>
<a class="card" href="reader/index.html"><h3>108 Upaniṣads reader</h3><p>8,328 source passages, chapter navigation, Vedic evidence and native search.</p><span>Open reader →</span></a>
<a class="card" href="#commentaries"><h3>Complete commentary register</h3><p>108 works, 111 indexed Sanskrit commentary starts across eight Adyar Library volumes.</p><span>Read source register →</span></a>
<a class="card" href="#slices"><h3>Edition-scoped reading slices</h3><p>8,604 reading slices, exact citation and marker search, byte-preserving SQLite index.</p><span>Read API and verification →</span></a>
<a class="card" href="reader/knowledge/index.html"><h3>Knowledge research index</h3><p>122,058 source spans, grammatical candidates, concepts and evidence-linked relationships.</p><span>Open research index →</span></a>
<a class="card" href="#expansion"><h3>Expanded grammar &amp; original Sanskrit commentaries</h3><p>44,882 candidate-bearing occurrences and 1,202 commentary sections from eight works.</p><span>Explore expansion →</span></a><a class="card" href="#attested"><h3>Attested morphology and recursive compounds</h3><p>Independent DCS word-form witnesses, recursive candidate trees and mixed Sanskrit commentary editions.</p><span>Explore analysis →</span></a><a class="card" href="#source-checklist"><h3>Commentary verification checklist</h3><p>Kena, Muṇḍaka and Śvetāśvatara source and licensing gates.</p><span>Read checklist →</span></a><a class="card" href="#documents"><h3>Document archive</h3><p>All VARṆA Markdown documents, including earlier drafts and research reviews.</p><span>Browse documents →</span></a></div>
<h2>Vedic textual integrity</h2><p><a href="#recitation">VRC Engine — eleven pāṭhas, Chandas and accent validation</a> — a dedicated read-only engine with scoped sandhi and witness variants. <a href="#srutisvara">Śrutisvara (श्रुतिस्वर)</a> extends it with source-scoped phonetic realization and acoustic reference analysis.</p><h2>Separation of concerns</h2><div class="layers"><div><strong>Canonical core</strong><small>Native six-bit segment stream</small></div><div><strong>Grammar</strong><small>Pāṇinian rules and masks</small></div><div><strong>Vedic realization</strong><small>Svara, Yama, Nāsikya, timing</small></div><div><strong>Source fidelity</strong><small>Śākhā, edition and archived bytes</small></div></div><p>ITRANS, SLP1, IAST and Unicode are interoperability adapters, not core dependencies. Khagola's astronomical wire format stays unchanged.</p>'''
page('overview','Overview',overview)
navs=[('Start here',[('overview','Overview'),('documents','All documents')]),('Current candidate',list(zip(candidate_ids,candidate_labels))+[('reference','Reference codec & tests'),('adapters','Script & Vedic adapters'),('gate1','Śākhā evidence matrix'),('compiled','Compiled codec & benchmarks'),('rc2','RC2 release-gate report'),('integration','Engine integration & master TLV registry'),('corpus','Corpus resolution audit'),('notation','Praṇava & Vedic nasal notation'),('residual','Residual markers & pluta audit'),('final-evidence','Final residual evidence audit'),('locus','Upaniṣads reader & locus'),('commentaries','108-work commentary register'),('slices','Reading slices & citation index'),('knowledge','Morphology, semantics & graph'),('expansion','Expanded grammar & Sanskrit commentary'),('attested','Attested analysis & recursive compounds'),('source-checklist','Commentary source checklist'),('recursive-tests','Recursive splitter tests'),('recitation','VRC Engine · pāṭha, chandas & accents'),('srutisvara','Śrutisvara · Śikṣā & phonetic realization'),('production','Production hardening & release gates')]),('Research history',[(x[0],x[1]) for x in files[1:4]])]
content=(docs/files[0][2]).read_text()
parts=re.split(r'(?m)(?=^## )',content)
assert len(parts)==7
for i,(id,label) in enumerate(zip(candidate_ids,candidate_labels)):
    page(id,label,render((parts[0] if i==0 else '')+parts[i+1]),files[0][2])
for id,label,filename in files[1:]:
    page(id,label,render((docs/filename).read_text()),filename)
document_cards=[]
for id,label,filename in files:
    raw=(docs/filename).read_bytes()
    version='Current candidate' if id=='candidate' else ('Historical · wire-incompatible' if id=='v01' else ('Executable reference' if id in ('reference','adapters','compiled','rc2','integration','corpus','notation','residual','final-evidence') else 'Research review'))
    document_cards.append(f'<article class="card"><small>{version}</small><h3>{esc(label)}</h3><p>{esc(filename)}</p><div class="doc-actions"><a href="#{("core" if id=="candidate" else id)}">Read online</a><a href="docs/{filename}" download>Markdown ↓</a></div><details><summary>SHA-256 · {len(raw):,} bytes</summary><code>{hashlib.sha256(raw).hexdigest()}</code></details></article>')
page('documents','All documents','<h1>Document archive</h1><p>The current specification and reference supplement are updated; earlier reviews are preserved. The current candidate supersedes earlier wire proposals; reviews are retained as research history.</p><div class="cards">'+''.join(document_cards)+'</div><p><a href="https://github.com/JayaKumarPommala/VARNA/tree/varna-v0.2">Browse the GitHub branch ↗</a></p>')
menu=''.join(f'<div class="group"><button type="button" class="group-toggle" aria-expanded="true">{esc(g)}</button><div class="links">'+''.join(f'<a href="#{id}" data-section="{id}">{esc(label)}</a>' for id,label in items)+'</div></div>' for g,items in navs)
template=(ROOT/'site-template.html').read_text()
assert template.count('<!--MENU-->')==1 and template.count('<!--PAGES-->')==1
(ROOT/'index.html').write_text(template.replace('<!--MENU-->',menu).replace('<!--PAGES-->','\n'.join(pages)),encoding='utf-8')
