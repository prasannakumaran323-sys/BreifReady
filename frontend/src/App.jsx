import { useMemo, useState } from 'react'
import { Activity, AlertTriangle, ArrowRight, Check, CheckCircle2, ClipboardList, Download, FileText, FolderClock, HelpCircle, Image as ImageIcon, LayoutDashboard, LoaderCircle, Menu, Plus, Printer, Search, ShieldCheck, Sparkles, Target, Trash2, X } from 'lucide-react'

const API = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '')

function formatApiError(detail, fallback) {
  if (!detail) return fallback
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const msgs = detail.map(item => (typeof item === 'string' ? item : item?.msg || JSON.stringify(item))).filter(Boolean)
    return msgs.length ? msgs.join('; ') : fallback
  }
  if (typeof detail === 'object') {
    return detail.message || detail.detail || detail.error || fallback
  }
  return String(detail)
}
const sample = "I want to build a food delivery application where customers can order food from restaurants. It should have a simple interface and allow users to track their orders. I need the application soon. It should work on mobile devices. The payment system should be secure."

function App() {
  const [page,setPage] = useState('Dashboard')
  const [request,setRequest] = useState('')
  const [analysis,setAnalysis] = useState(() => { try { return JSON.parse(localStorage.getItem('briefready-analysis')) } catch { return null } })
  const [answers,setAnswers] = useState(() => { try { return JSON.parse(localStorage.getItem('briefready-answers') || '{}') } catch { return {} } })
  const [generatedBrief,setGeneratedBrief] = useState(() => localStorage.getItem('briefready-brief-generated') || '')
  const [editedBrief,setEditedBrief] = useState(() => localStorage.getItem('briefready-brief-edited') || '')
  const [briefSaved,setBriefSaved] = useState(() => Boolean(localStorage.getItem('briefready-brief-edited') || localStorage.getItem('briefready-brief-generated')))
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [filter,setFilter] = useState('ALL')
  const [mobileNav,setMobileNav] = useState(false)
  const [projects,setProjects] = useState([])
  const [images,setImages] = useState([])
  const [imgPrompt,setImgPrompt] = useState('')
  const [imgBusy,setImgBusy] = useState(false)
  const brief = editedBrief || generatedBrief
  const hasEdits = Boolean(editedBrief && editedBrief !== generatedBrief)

  const loadProjects = async () => {
    try {
      const res = await fetch(`${API}/api/projects`)
      if (res.ok) { const d = await res.json(); setProjects(d.projects || []) }
    } catch {}
  }
  const loadImages = async () => {
    try {
      const res = await fetch(`${API}/api/images`)
      if (res.ok) { const d = await res.json(); setImages(d.images || []) }
    } catch {}
  }
  const openProject = async (id) => {
    setBusy(true); setError('')
    try {
      const res = await fetch(`${API}/api/projects/${id}`)
      const d = await res.json()
      if (!res.ok) throw new Error(d.detail || 'Could not load project')
      setAnalysis(d.analysis); setAnswers(d.answers || {}); setGeneratedBrief(d.brief_generated || ''); setEditedBrief(d.brief_edited || ''); setBriefSaved(true)
      localStorage.setItem('briefready-analysis', JSON.stringify(d.analysis))
      localStorage.setItem('briefready-answers', JSON.stringify(d.answers || {}))
      if (d.brief_generated) localStorage.setItem('briefready-brief-generated', d.brief_generated)
      else localStorage.removeItem('briefready-brief-generated')
      if (d.brief_edited) localStorage.setItem('briefready-brief-edited', d.brief_edited)
      else localStorage.removeItem('briefready-brief-edited')
      setPage('Requirements')
    } catch(e) { setError(e.message) } finally { setBusy(false) }
  }
  const removeProject = async (id) => {
    try {
      const res = await fetch(`${API}/api/projects/${id}`, { method: 'DELETE' })
      if (res.ok) setProjects(prev => prev.filter(p => p.id !== id))
    } catch {}
  }
  const generateImage = async () => {
    const prompt = imgPrompt.trim() || (analysis ? `Clean minimalist UI mockup for: ${analysis.project_title}` : '')
    if (prompt.length < 5) return
    setImgBusy(true); setError('')
    try {
      const res = await fetch(`${API}/api/images/generate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt }) })
      const d = await res.json()
      if (!res.ok) throw new Error(formatApiError(d.detail || d.error, 'Image generation failed'))
      setImages(prev => [d, ...prev]); setImgPrompt('')
    } catch(e) { setError(e.message) } finally { setImgBusy(false) }
  }

  const counts = useMemo(() => ({
    TOTAL: analysis?.requirements?.length || 0,
    CONFIRMED: analysis?.requirements?.filter(x=>x.classification==='CONFIRMED').length || 0,
    UNCLEAR: analysis?.requirements?.filter(x=>x.classification==='UNCLEAR').length || 0,
    MISSING: analysis?.requirements?.filter(x=>x.classification==='MISSING').length || 0,
    RISKS: analysis?.project_risks?.length || 0
  }),[analysis])
  const riskCounts = useMemo(() => ({
    HIGH: analysis?.project_risks?.filter(r=>(r.priority||'MEDIUM')==='HIGH').length || 0,
    MEDIUM: analysis?.project_risks?.filter(r=>(r.priority||'MEDIUM')==='MEDIUM').length || 0,
    LOW: analysis?.project_risks?.filter(r=>(r.priority||'MEDIUM')==='LOW').length || 0
  }),[analysis])
  const answeredCount = useMemo(() => Object.values(answers || {}).filter(Boolean).length, [answers])
  const nav = [
    ['Dashboard',LayoutDashboard],['New Analysis',Plus],['Requirements',ClipboardList],
    ['Questions',HelpCircle],['Risk Analysis',AlertTriangle],['Project Brief',FileText],
    ['Concept Images',ImageIcon],['History',FolderClock]
  ]
  const analyze = async () => {
    setBusy(true); setError('')
    try {
      const res = await fetch(`${API}/api/analyze`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({request_text:request})})
      const data = await res.json()
      if (!res.ok) throw new Error(formatApiError(data.detail || data.error, 'Analysis failed'))
      setAnalysis(data); setAnswers({}); setGeneratedBrief(''); setEditedBrief(''); setBriefSaved(false)
      localStorage.setItem('briefready-analysis',JSON.stringify(data))
      localStorage.removeItem('briefready-answers')
      localStorage.removeItem('briefready-brief-generated')
      localStorage.removeItem('briefready-brief-edited')
      setPage('Requirements')
    } catch(e) { setError(e.message || 'Could not connect to backend. Is FastAPI running?') }
    finally { setBusy(false) }
  }
  const saveAnswer = (id,value) => {
    const next = {...answers,[id]:value}; setAnswers(next); localStorage.setItem('briefready-answers',JSON.stringify(next))
  }
  const buildBrief = async () => {
    if (!analysis) return
    if (hasEdits && !window.confirm('You have saved manual edits to the brief. Regenerating will replace your current draft. Continue?')) return
    setBusy(true)
    try {
      const res = await fetch(`${API}/api/brief/generate`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({analysis,answers})})
      const data = await res.json()
      if (!res.ok) throw new Error(formatApiError(data.detail || data.error, 'Brief generation failed'))
      setGeneratedBrief(data.markdown); setEditedBrief(''); setBriefSaved(true)
      localStorage.setItem('briefready-brief-generated', data.markdown)
      localStorage.removeItem('briefready-brief-edited')
      setPage('Project Brief')
    } catch(e) { setError(e.message) }
    finally { setBusy(false) }
  }
  const updateBriefText = (val) => {
    setEditedBrief(val)
    localStorage.setItem('briefready-brief-edited', val)
    setBriefSaved(true)
  }
  const resetBriefEdits = () => {
    setEditedBrief('')
    localStorage.removeItem('briefready-brief-edited')
    setBriefSaved(true)
  }
  const download = () => {
    const content = brief || '# Project brief\n\nGenerate a brief first.'
    const blob = new Blob([content],{type:'text/markdown'})
    const url = URL.createObjectURL(blob); const a = document.createElement('a')
    a.href=url; a.download='briefready-project-brief.md'; a.click(); URL.revokeObjectURL(url)
  }
  const setClassification = (id,value) => {
    const next = {...analysis,requirements:analysis.requirements.map(r=>r.id===id?{...r,classification:value}:r)}
    setAnalysis(next); localStorage.setItem('briefready-analysis',JSON.stringify(next))
  }
  const current = nav.find(x=>x[0]===page)?.[0] || 'Dashboard'

  return <div className="app-shell">
    <main className="main">
      <header className="topbar">
        <div className="topbar-brand">
          <img src="/brand/briefready-logo.png" alt="BriefReady logo" className="brand-logo"/>
          <div><b>BriefReady</b><small>{current}{analysis?` · ${analysis.project_title}`:''}</small></div>
        </div>
        <div className="top-right">
          <span className={`mode-badge ${analysis?.mode==='GEMINI_AI'?'ai':'demo'}`}>
            <span className={`status-dot ${analysis?.mode==='GEMINI_AI'?'ai':'demo'}`}></span>
            {analysis?.mode==='GEMINI_AI'?'Gemini AI Mode':'Rule-based Demo Mode'}
          </span>
          {analysis&&<button className="secondary" onClick={buildBrief} disabled={busy}><Sparkles size={14}/> Generate brief</button>}
        </div>
      </header>
      <div className="content">
        {error&&<div className="error"><AlertTriangle size={17}/>{error}<button onClick={()=>setError('')}><X size={15}/></button></div>}
        {page==='Dashboard'&&<Dashboard analysis={analysis} counts={counts} answeredCount={answeredCount} brief={brief} hasEdits={hasEdits} projects={projects} onNew={()=>setPage('New Analysis')} onResume={()=>setPage('Requirements')} onGoBrief={()=>setPage('Project Brief')} onOpenProject={openProject} onLoadProjects={loadProjects}/>}
        {page==='New Analysis'&&<section><Heading eyebrow="START WITH THE REQUEST" title="New project analysis" sub="Paste the request as you received it. BriefReady will separate explicit facts from uncertainty and gaps."/><div className="panel input-panel"><label htmlFor="project-request-input">PROJECT REQUEST</label><textarea id="project-request-input" name="request_text" value={request} onChange={e=>setRequest(e.target.value)} placeholder="Paste the client's project request here..." rows={9}/><div className="input-footer"><span>{request.length.toLocaleString()} / 12,000 characters</span><button className="text-button" onClick={()=>setRequest(sample)}>Load sample request</button></div><div className="action-row"><span className="hint"><ShieldCheck size={15}/> Remove sensitive information before submitting.</span><button className="primary" disabled={busy||request.trim().length<30} onClick={analyze}>{busy?<><LoaderCircle className="spin" size={17}/> Analyzing</>:<><Sparkles size={17}/> Analyze request <ArrowRight size={16}/></>}</button></div></div></section>}
        {page==='Requirements'&&<section><Heading eyebrow="REQUIREMENT INTELLIGENCE" title="Requirements" sub="Review each extracted item, inspect its source, and correct the classification when needed."/><RequireView analysis={analysis} filter={filter} setFilter={setFilter} setClassification={setClassification}/></section>}
        {page==='Questions'&&<section><Heading eyebrow="RESOLVE THE OPEN GAPS" title="Clarification questions" sub="Answer the questions before approving the project brief. Answers are stored separately from the original request."/><QuestionView analysis={analysis} answers={answers} saveAnswer={saveAnswer}/></section>}
        {page==='Risk Analysis'&&<section><Heading eyebrow="EARLY WARNING" title="Potential project risks" sub="These are possible risks associated with unresolved information, not predictions of certain failure."/><RiskView analysis={analysis}/></section>}
        {page==='Project Brief'&&<section><Heading eyebrow="EDITABLE OUTPUT" title="Project brief" sub="Generate a structured draft, edit it, and review every unresolved item before approval."/><div className="panel"><div className="panel-head"><div><b>Marked-up project brief</b><small>Editable Markdown draft · {hasEdits?'Edited by user':'Original generated draft'}</small></div><div className="brief-actions">{hasEdits&&<button className="secondary" onClick={resetBriefEdits}>Revert to generated</button>}<button className="secondary" onClick={buildBrief} disabled={!analysis||busy}>{busy?<LoaderCircle className="spin" size={16}/>:<Sparkles size={16}/>} Generate brief</button></div></div>{brief?<><textarea id="brief-editor" name="brief_markdown" aria-label="Editable Markdown project brief" className="brief-editor" value={brief} onChange={e=>updateBriefText(e.target.value)}/><div className="action-row"><span className="hint">{hasEdits?(briefSaved?'Edits saved locally in browser':'Unsaved local edits'):'Draft generated · Review before approval'}</span><div className="brief-actions"><button className="secondary" onClick={()=>window.print()}><Printer size={16}/> Print / PDF</button><button className="primary" onClick={download}><Download size={16}/> Download .md</button></div></div></>:<div className="empty"><FileText size={30}/><b>No brief generated yet</b><p>Run an analysis, then generate your editable project brief.</p><button className="primary" onClick={()=>setPage(analysis?'Requirements':'New Analysis')}>{analysis?'Review requirements':'Start analysis'}</button></div>}</div></section>}
        {page==='Concept Images'&&<section><Heading eyebrow="FREE AI VISUALS" title="Concept images" sub="Generate project concept visuals using Pollinations.ai (free, no API key required)."/><div className="panel input-panel"><label htmlFor="image-prompt-input">IMAGE PROMPT</label><textarea id="image-prompt-input" name="image_prompt" rows={3} value={imgPrompt} onChange={e=>setImgPrompt(e.target.value)} placeholder={analysis?`e.g. Clean minimalist UI mockup for: ${analysis.project_title}`:'Describe the concept visual you want to generate...'}/><div className="action-row"><span className="hint">Provider: Pollinations.ai (Free public endpoint)</span><button className="primary" disabled={imgBusy||(imgPrompt.trim().length<5&&!analysis)} onClick={generateImage}>{imgBusy?<><LoaderCircle className="spin" size={16}/> Generating</>:<><ImageIcon size={16}/> Generate image</>}</button></div></div><div className="panel"><div className="panel-head"><div><b>Generated concepts</b><small>{images.length} saved images</small></div></div>{images.length===0?<EmptyState text="No concept images generated yet."/>:<div className="image-grid">{images.map(img=><div className="image-card" key={img.id}><img src={img.image_url} alt={img.prompt} loading="lazy"/><div className="image-meta"><p>{img.prompt}</p><a className="text-button" href={img.image_url} target="_blank" rel="noreferrer"><Download size={14}/> Open / Download</a></div></div>)}</div>}</div></section>}
        {page==='History'&&<section><Heading eyebrow="SAVED WORKSPACES" title="Project history" sub="Reopen any previously analyzed project stored in your local SQLite database."/><div className="panel"><div className="panel-head"><div><b>Saved analyses</b><small>{projects.length} projects in SQLite</small></div><button className="secondary" onClick={loadProjects}>Refresh</button></div>{projects.length===0?<EmptyState text="No saved projects yet. Run an analysis to save it automatically."/>:<div className="history-list">{projects.map(p=><div className="history-row" key={p.id}><div><b>{p.title}</b><small>{p.id} · {p.mode==='GEMINI_AI'?'Gemini AI Mode':'Rule-based Demo Mode'} · {p.counts.confirmed}C / {p.counts.unclear}U / {p.counts.missing}M</small></div><div className="brief-actions"><button className="secondary" onClick={()=>openProject(p.id)}>Open</button><button className="secondary" aria-label={`Delete ${p.id}`} onClick={()=>removeProject(p.id)}><Trash2 size={14}/></button></div></div>)}</div>}</div></section>}
      </div>
    </main>
    <nav className="floating-dock" aria-label="Primary navigation">
      {nav.map(([name,Icon])=>(
        <button
          key={name}
          type="button"
          aria-current={page===name?'page':undefined}
          aria-label={name}
          onClick={()=>{setPage(name);if(name==='History')loadProjects();if(name==='Concept Images')loadImages()}}
          className={`dock-item ${page===name?'active':''}`}
        >
          <Icon size={17}/>
          <span className="dock-label">{name==='Risk Analysis'?'Risks':name==='Concept Images'?'Images':name==='New Analysis'?'New':name==='Project Brief'?'Brief':name}</span>
          {name==='Questions'&&analysis?.clarification_questions?.length>0&&<em className="dock-badge">{analysis.clarification_questions.length}</em>}
        </button>
      ))}
    </nav>
  </div>
}

function Heading({eyebrow,title,sub}) { return <div className="page-heading"><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{sub}</p></div> }
function Dashboard({analysis,counts,answeredCount,brief,hasEdits,projects,onNew,onResume,onGoBrief,onOpenProject,onLoadProjects}) {
  const confirmed = analysis?.requirements?.filter(r => r.classification === 'CONFIRMED') || []
  const unclear = analysis?.requirements?.filter(r => r.classification === 'UNCLEAR') || []
  const missing = analysis?.requirements?.filter(r => r.classification === 'MISSING') || []
  const contradictions = analysis?.possible_contradictions || []
  const unclearIds = new Set(unclear.map(r => r.source_sentence_id).filter(Boolean))
  const sentences = analysis?.source_sentences || []
  const readiness = counts.TOTAL > 0 ? Math.round((counts.CONFIRMED / counts.TOTAL) * 100) : 0

  return <section>
    <div className="intel-hero">
      <div>
        <div className="eyebrow">Brief Intelligence Canvas</div>
        <h1>Make every requirement make sense.</h1>
        <p>Transform unclear client conversations into structured, actionable project briefs.</p>
        <button className="intel-cta" onClick={onNew}><Plus size={16}/> Start new analysis <ArrowRight size={15}/></button>
      </div>
      <div className="intel-pulse">
        <div className="pulse-row"><span>Confirmed requirements</span><strong>{counts.CONFIRMED}</strong></div>
        <div className="pulse-row"><span>Ambiguous statements</span><strong>{counts.UNCLEAR}</strong></div>
        <div className="pulse-row"><span>Missing details</span><strong>{counts.MISSING}</strong></div>
        <div className="pulse-row em"><span>Contradictions</span><strong>{contradictions.length}</strong></div>
      </div>
    </div>

    {analysis ? <div className="canvas-grid">
      <div className="canvas-center">
        <div className="transcript-box">
          <div className="doc-label">
            <span>RAW CLIENT INPUT</span>
            <span>{sentences.length} source sentences</span>
          </div>
          <div className="doc-raw-body">
            {sentences.length ? sentences.map(s => (
              <span key={s.id} className={unclearIds.has(s.id) ? 'hl-vague' : ''}>{s.text} </span>
            )) : 'No original source sentences recorded.'}
          </div>
          <div className="doc-footnote"><span><i/>Highlighted text flagged as ambiguous</span></div>
        </div>

        <div className="node-cluster">
          <div className="doc-label olive">
            <span>REQUIREMENT INTELLIGENCE NODES</span>
            <button className="text-button" onClick={onResume}>Inspect all →</button>
          </div>
          <div className="node-groups">
            <div className="node-group confirmed">
              <div className="node-group-head"><span>Confirmed</span><span>{confirmed.length}</span></div>
              {confirmed.slice(0, 3).map(r => <div className="intel-node" key={r.id}>{r.requirement_text}</div>)}
              {confirmed.length === 0 && <div className="intel-node">None confirmed yet.</div>}
            </div>
            <div className="node-group ambiguous">
              <div className="node-group-head"><span>Ambiguous</span><span>{unclear.length}</span></div>
              {unclear.slice(0, 3).map(r => <div className="intel-node" key={r.id}>{r.requirement_text}</div>)}
              {unclear.length === 0 && <div className="intel-node">None flagged.</div>}
            </div>
            <div className="node-group missing">
              <div className="node-group-head"><span>Missing</span><span>{missing.length}</span></div>
              {missing.slice(0, 3).map(r => <div className="intel-node" key={r.id}>{r.requirement_text}</div>)}
              {missing.length === 0 && <div className="intel-node">None missing.</div>}
            </div>
            <div className="node-group conflict">
              <div className="node-group-head"><span>Contradictions</span><span>{contradictions.length}</span></div>
              {contradictions.slice(0, 2).map((c, i) => <div className="intel-node" key={i}>{c}</div>)}
              {contradictions.length === 0 && <div className="intel-node">None detected.</div>}
            </div>
          </div>
        </div>
      </div>

      <aside className="right-panel">
        <div className="readiness-meter">
          <div className="readiness-top">
            <span>Project Readiness</span>
            <strong>{readiness}%</strong>
          </div>
          <div className="readiness-track"><div className="readiness-fill" style={{width: `${readiness}%`}}/></div>
          <small style={{color:'var(--text-muted)',fontSize:11}}>Share of extracted requirements currently Confirmed ({counts.CONFIRMED}/{counts.TOTAL}).</small>
        </div>

        <div className="spec-sec">
          <h4>Risks &amp; Clarifications</h4>
          <p>{counts.RISKS} potential risk(s) · {answeredCount}/{analysis.clarification_questions?.length || 0} questions answered</p>
        </div>

        <div className="spec-sec">
          <h4>Live Brief Preview</h4>
          <div className="brief-preview">{brief ? brief.slice(0, 420) : `# ${analysis.project_title}\n\n## Objective\n${analysis.project_objective}\n\nClick below to open or generate the editable Markdown brief.`}</div>
        </div>

        <button className="primary" onClick={onGoBrief}>Open full brief <ArrowRight size={14}/></button>
      </aside>
    </div> : <div className="panel"><EmptyState text="Start a new analysis to populate the Brief Intelligence Canvas and live brief preview."/></div>}

    <div className="panel">
      <div className="panel-head">
        <div><b>Recent workspaces</b><small>Saved analyses from local SQLite storage</small></div>
        <button className="text-button" onClick={onLoadProjects}>Refresh</button>
      </div>
      {projects.length === 0 ? (
        <p style={{fontSize:12,color:'var(--text-muted)',margin:0}}>No saved projects loaded yet. Click Refresh or start a new analysis.</p>
      ) : (
        <div className="history-list">
          {projects.slice(0, 4).map(p => (
            <div className="history-row" key={p.id}>
              <div>
                <b>{p.title}</b>
                <small>{p.updated_at ? new Date(p.updated_at).toLocaleDateString() : p.id} · {p.counts.confirmed}C / {p.counts.unclear}U / {p.counts.missing}M</small>
              </div>
              <button className="secondary" onClick={() => onOpenProject(p.id)}>Open</button>
            </div>
          ))}
        </div>
      )}
    </div>
  </section>
}
function Stat({label,value,color,icon:Icon}) {return <div className={`stat ${color}`}><div className="stat-top"><span>{label}</span><Icon size={17}/></div><strong>{value}</strong><small>Latest analysis</small></div>}
function RequireView({analysis,filter,setFilter,setClassification}) {
  if(!analysis) return <EmptyState text="Run an analysis to see extracted requirements."/>
  const items=analysis.requirements.filter(r=>filter==='ALL'||r.classification===filter)
  return <><div className="stats-grid compact">{[['CONFIRMED','Confirmed','green'],['UNCLEAR','Unclear','amber'],['MISSING','Missing','red']].map(([key,label,color])=><button key={key} onClick={()=>setFilter(filter===key?'ALL':key)} className={`stat filter-stat ${color} ${filter===key?'selected':''}`}><div className="stat-top"><span>{label}</span><span>{analysis.requirements.filter(r=>r.classification===key).length}</span></div><small>Click to filter</small></button>)}</div><div className="panel"><div className="panel-head"><div><b>Extracted requirements</b><small>{items.length} items · {analysis.mode==='GEMINI_AI'?'Gemini AI analysis':'Rule-based demo mode'}</small></div><select id="requirement-filter" name="requirement_filter" aria-label="Filter requirements by status" value={filter} onChange={e=>setFilter(e.target.value)}><option value="ALL">All statuses</option><option value="CONFIRMED">Confirmed</option><option value="UNCLEAR">Unclear</option><option value="MISSING">Missing</option></select></div>{items.length===0?<EmptyState text="No items in this category."/>:items.map(r=><div className="requirement" key={r.id}><div className="req-main"><div className="req-id">{r.id} · {r.category}</div><b>{r.requirement_text}</b><p>{r.explanation}</p>{r.source_quote&&<div className="source"><span> SOURCE {r.source_sentence_id}</span>“{r.source_quote}” <Check size={13}/></div>}{!r.source_quote&&<div className="source no-source">No verified source quotation is available.</div>}</div><div className="req-controls"><span className={`pill ${r.classification.toLowerCase()}`}>{r.classification}</span><select id={`req-class-${r.id}`} name={`classification_${r.id}`} aria-label={`Change classification for ${r.id}`} value={r.classification} onChange={e=>setClassification(r.id,e.target.value)}><option value="CONFIRMED">Confirmed</option><option value="UNCLEAR">Unclear</option><option value="MISSING">Missing</option></select></div></div>)}</div></>
}
function QuestionView({analysis,answers,saveAnswer}) {
  if(!analysis) return <EmptyState text="Run an analysis to generate clarification questions."/>
  return <div className="panel"><div className="panel-head"><div><b>Questions to resolve</b><small>{analysis.clarification_questions.length} prioritized questions</small></div><span className="pill unclear">{Object.keys(answers).filter(k=>answers[k]).length} answered</span></div>{analysis.clarification_questions.map(q=><div className="question" key={q.id}><div className="question-top"><span className={`priority ${q.priority.toLowerCase()}`}>{q.priority} PRIORITY</span><span className="req-id">{q.id}</span></div><b>{q.question}</b><p>{q.reason}</p><textarea id={`answer-${q.id}`} name={`answer_${q.id}`} aria-label={`Answer for ${q.id}: ${q.question}`} rows="2" value={answers[q.id]||''} onChange={e=>saveAnswer(q.id,e.target.value)} placeholder="Enter the requester's answer..."/><div className="answer-foot"><span>{answers[q.id]?'Saved as user-provided information':'Not answered yet'}</span>{answers[q.id]&&<CheckCircle2 size={15}/>}</div></div>)}</div>
}
function RiskView({analysis}) {
  if(!analysis) return <EmptyState text="Run an analysis to identify potential risks."/>
  return <div className="panel"><div className="panel-head"><div><b>Risk register</b><small>Based on gaps and unresolved requirements</small></div><AlertTriangle className="muted" size={18}/></div>{analysis.project_risks.length?analysis.project_risks.map((r,i)=><div className="risk" key={i}><span className={`priority ${(r.priority||'MEDIUM').toLowerCase()}`}>{r.priority||'MEDIUM'}</span><div><b>{r.risk}</b><p>{r.cause}</p></div></div>):<EmptyState text="No potential risks were returned. Review missing information as well."/>}{analysis.missing_information?.length>0&&<div className="missing-box"><b>Missing information to resolve</b>{analysis.missing_information.map((m,i)=><span key={i}>• {m}</span>)}</div>}{analysis.possible_contradictions?.length>0&&<div className="missing-box"><b>Potential contradictions</b>{analysis.possible_contradictions.map((m,i)=><span key={i}>• {m}</span>)}</div>}</div>
}
function EmptyState({text}) {return <div className="empty"><Search size={28}/><p>{text}</p></div>}
export default App
