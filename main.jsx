import React, { useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

const upcoming = m => ['TIMED','SCHEDULED'].includes(m.status)
async function request(path, options) {
  const res = await fetch('/api/' + path, options)
  if (!res.ok) throw Error('Could not load data. Check the server and reload.')
  return res.json()
}

function App() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [week, setWeek] = useState(1)
  const [pick, setPick] = useState(null)
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    request('league').then(d => {
      setData(d)
      setWeek((d.matches.find(upcoming) || d.matches.at(-1)).week)
    }).catch(e => setError(e.message))
  }, [])
  if (!data) return <main>{error || 'Loading league…'}</main>
  const {matches,table,demo} = data
  const weeks = [...new Set(matches.map(m=>m.week))].sort((a,b)=>a-b)
  const filtered = matches.filter(m => query.trim()
    ? [m.home,m.away].some(t=>t.toLowerCase().includes(query.trim().toLowerCase()))
    : m.week === week)
  function choose(m) { setPick(m); setPreview(null); setError('') }
  async function calculate(e) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setBusy(true)
    try {
      setPreview(await request('scenario/'+pick.id, {method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({home:Number(form.get('home')),away:Number(form.get('away'))})}))
      setError('')
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  return <>
    <header><div><b><i/>Pitch<span>IQ</span></b>
      <small>{demo?'Demo · Simulated fixtures':'Premier League · Imported snapshot'}</small></div></header>
    <main>
      <section className="hero">
        <div className="pitch"><div/></div>
        <strong>LEAGUE LAB</strong>
        <h1>What if they win?</h1>
        <p>Pick a fixture, enter a score and see who moves up the table.</p>
      </section>
      <div className="columns">
        <article>
          <div className="bar"><h2>Matches</h2>
            <select aria-label="Matchweek" value={week} disabled={busy}
              onChange={e=>{setWeek(Number(e.target.value));setQuery('');choose(null)}}>
              {weeks.map(w=><option key={w} value={w}>Week {w}</option>)}
            </select></div>
          <input type="search" placeholder="Search teams across all weeks" aria-label="Search teams"
            value={query} disabled={busy} onChange={e=>{setQuery(e.target.value);choose(null)}}/>
          {error && <p role="alert">{error}</p>}
          {!filtered.length && <p>No matches found. Try another club.</p>}
          <div className="games">{filtered.map(m=><React.Fragment key={m.id}>
            <button className={'game '+(pick===m?'active':'')} disabled={busy || !upcoming(m)}
              onClick={()=>choose(m)} aria-pressed={pick===m}>
              <small>Week {m.week} · {m.date && new Date(m.date).toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short'})+' · '}
                {m.a!==null?'Full time':upcoming(m)?'Simulate score':m.status}</small>
              <b>{m.home}</b><em>{m.a===null?'vs':m.a+' – '+m.b}</em><b>{m.away}</b>
            </button>
            {pick===m && <form onSubmit={calculate} onChange={()=>setPreview(null)}>
              <div className="scores">{['home','away'].map(side=><label key={side}>{m[side]}
                <input name={side} type="number" min="0" max="99" defaultValue="0" required disabled={busy}/></label>)}</div>
              <button disabled={busy}>Update table</button>
              <button type="button" disabled={busy} onClick={()=>choose(null)}>Reset</button>
            </form>}
          </React.Fragment>)}</div>
        </article>
        <article>
          <div className="bar"><h2>Standings</h2><strong aria-live="polite">{preview?'PROJECTED':'CURRENT'}</strong></div>
          <table><thead><tr>{['#','Club','P','GD','Form','Pts'].map(h=><th key={h}>{h}</th>)}</tr></thead>
            <tbody>{(preview || table).map((r,i)=>{
              const diff=table.findIndex(t=>t.team===r.team)-i
              return <tr key={r.team} className={pick && [pick.home,pick.away].includes(r.team)?'chosen':''}>
                <td>{i+1}</td><td>{r.team} {diff!==0 && <span>{diff>0?'↑':'↓'}{Math.abs(diff)}</span>}</td>
                <td>{r.played}</td><td>{r.gd>0?'+':''}{r.gd}</td>
                <td>{r.form.map((f,j)=><small className={f} key={j}>{f}</small>)}</td><td><b>{r.pts}</b></td>
              </tr>
            })}</tbody></table>
          <p>Form runs oldest to newest. Ties use goal difference, goals scored, then club name.</p>
        </article>
      </div>
      <footer>{demo?'Fictional eight-club season · For demonstration only':'Data provided by football-data.org · Times shown locally · Calculated standings exclude points deductions'}</footer>
    </main>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
