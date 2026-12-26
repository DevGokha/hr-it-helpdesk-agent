import React,{useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
const prompts = ['How much annual leave do I get?', 'How many leave days do I have left?', 'How do I connect to VPN?', 'Create a VPN ticket']

function speak(answer) {
  if (window.speechSynthesis) {
    speechSynthesis.cancel()
    speechSynthesis.speak(new SpeechSynthesisUtterance(answer))
  }
}

function Desk(){
  const [q,setQ] = useState('')
  const [reply,setReply] = useState(null)
  const [status,setStatus] = useState('')
  const [error,setError] = useState('')

  async function ask(question,voice=false){
    if(!question.trim()) return
    setQ('')
    setStatus('Checking…')
    setError('')
    setReply(null)
    try {
      const res=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})})
      if(!res.ok) throw Error()
      const data=await res.json()
      setReply(data)
      if(voice) speak(data.answer)
    } catch {setError('Unable to send. Please try a shorter question or reconnect.')}
    finally {setStatus('')}
  }

  function listen(){
    window.speechSynthesis?.cancel()
    const mic=new Recognition()
    mic.lang='en-IN'
    setError('')
    setStatus('Listening…')
    mic.onresult=e=>ask(e.results[0][0].transcript,true)
    mic.onerror=()=>setError('Check microphone access and connection, or type your question.')
    mic.onend=()=>setStatus(s=>s==='Listening…'?'':s)
    mic.start()
  }

  return <main className="max-w-3xl mx-auto px-5">
    <header className="flex items-center justify-between py-7 border-b border-slate-300">
      <strong className="text-2xl tracking-tight">◈ Relay</strong><span className="text-sm">Employee support · Demo E102</span>
    </header>
    <section className="pt-14 pb-7">
      <p className="text-teal-800 font-bold text-xs tracking-widest">HR & IT HELPDESK</p>
      <h1 className="text-4xl sm:text-5xl tracking-tight font-semibold mt-3">How can we help?</h1>
      <p className="mt-4 text-slate-600">Check your balance, find a policy or open a support ticket.</p>
    </section>
    <form className="bg-white p-4 rounded-2xl shadow-md border border-slate-200" onSubmit={e=>{e.preventDefault();ask(q)}}>
      <textarea aria-label="Question" value={q} maxLength={500} onChange={e=>setQ(e.target.value)} className="w-full p-2 resize-none" placeholder="Ask about leave, passwords or VPN…" />
      <div className="flex justify-between">
        <button type="button" disabled={!Recognition||!!status} onClick={listen}>{Recognition?'◉ Speak':'Voice unavailable'}</button>
        <button disabled={!!status||!q.trim()} className="bg-teal-800 text-white">Ask Relay →</button>
      </div>
    </form>
    <div className="flex gap-2 flex-wrap my-5">{prompts.map(p=><button className="text-sm bg-white" key={p} disabled={!!status} onClick={()=>setQ(p)}>{p}</button>)}</div>
    <section aria-live="polite">{status||error|| (reply && <article className="rounded-xl bg-teal-50 border border-teal-200 p-6">
      <p className="text-lg">{reply.answer}</p>
      <div className="flex items-center justify-between gap-2 mt-4 text-sm text-teal-900"><span>{reply.source}</span>
      <button onClick={()=>speak(reply.answer)}>Listen</button></div>
    </article>)}</section>
    <footer className="text-xs text-slate-500 py-8">Use fictional data only. Your browser may process speech online.</footer>
  </main>
}
createRoot(document.getElementById('root')).render(<Desk/>)
