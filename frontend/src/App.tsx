import { useState } from 'react'
import { Sparkles, Disc3, Sliders, Download } from 'lucide-react'
import { ScaleViewer } from './components/ScaleViewer'

const DEFAULT_ABC = `X:1
T:Melodi Senja (Demo)
M:4/4
L:1/8
Q:1/4=110
K:C
"C"C2 E2 G2 E2 | "Am"A2 G2 E2 C2 | "F"F2 A2 c2 A2 | "G"G4 z4 |
"C"E2 G2 c2 G2 | "Am"A2 c2 e2 c2 | "Dm"d2 c2 B2 A2 | "G"G6 z2 |`

const DEFAULT_LYRICS = `[Verse]
Langit senja mulai meredup
Angin berhembus membawa rindu
[Chorus]
Melodi ini untukmu selalu
Mengalun lembut di dalam waktu`

export default function App() {
  const [backendUrl, setBackendUrl] = useState('')
  const [style, setStyle] = useState('Indonesian pop ballad, warm acoustic guitar, piano, soft drums, 110 BPM')
  const [lyrics, setLyrics] = useState(DEFAULT_LYRICS)
  const [cot, setCot] = useState<'full' | 'melody' | 'off'>('full')
  const [abc, setAbc] = useState(DEFAULT_ABC)
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const [statusMsg, setStatusMsg] = useState('Mode Demo Aktif (Siap untuk GitHub Pages & Synth Browser)')
  const [loading, setLoading] = useState(false)

  const handlePlan = async () => {
    setLoading(true)
    setStatusMsg('Menyusun rencana tangga nada & partitur...')
    try {
      if (!backendUrl.trim()) {
        // Static / GitHub Pages Demo fallback
        const title = lyrics.split('\n')[0]?.replace(/[\[\]]/g, '').slice(0, 28) || 'Lagu Baru'
        setAbc(
          `X:1\nT:${title}\nM:4/4\nL:1/8\nQ:1/4=112\nK:G\n"G"G2 B2 d2 B2 | "Em"e2 d2 B2 G2 | "C"c2 e2 g2 e2 | "D"d4 z4 |\n"G"B2 d2 g2 d2 | "Em"e2 g2 b2 g2 | "Am"a2 g2 f2 e2 | "D"d6 z2 |`
        )
        setStatusMsg('Rencana tangga nada (Demo) berhasil dibuat!')
        return
      }

      const res = await fetch(`${backendUrl.replace(/\/$/, '')}/api/plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ style, lyrics, cot }),
      })
      const data = await res.json()
      if (data.abc) setAbc(data.abc)
      setStatusMsg(`Plan selesai (${data.mode || 'backend'}).`)
    } catch {
      setStatusMsg('Gagal menghubungi backend; menggunakan mode Demo.')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateSong = async () => {
    setLoading(true)
    setStatusMsg('Menghasilkan lagu penuh & tangga nada...')
    try {
      if (!backendUrl.trim()) {
        await handlePlan()
        setStatusMsg('Mode Demo: Gunakan tombol "Putar Notasi (Synth)" di kanan, atau hubungkan Backend GPU untuk audio FLAC.')
        return
      }

      const res = await fetch(`${backendUrl.replace(/\/$/, '')}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ style, lyrics, abc, cot }),
      })
      const data = await res.json()
      if (data.abc) setAbc(data.abc)
      if (data.audio_url) {
        setAudioUrl(`${backendUrl.replace(/\/$/, '')}${data.audio_url}`)
      }
      setStatusMsg(`Lagu selesai dibuat (${data.mode || 'backend'})!`)
    } catch {
      setStatusMsg('Gagal menghubungi backend; cek URL API atau jalankan di mode Demo.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1 style={{ margin: 0, fontSize: '1.5rem', display: 'flex', alignItems: 'center', gap: 10 }}>
            <Disc3 size={26} color="#818cf8" />
            Studio Music — YuE2
          </h1>
          <p style={{ margin: '4px 0 0', color: 'var(--muted)', fontSize: '0.9rem' }}>
            Generate lagu langsung dengan visualisasi tangga nada, akor, dan partitur ABC yang jelas.
          </p>
        </div>

        <div style={{ minWidth: 280 }}>
          <label className="label">URL Backend YuE2 (opsional, kosongkan untuk GitHub Pages Demo)</label>
          <input
            className="input"
            placeholder="http://localhost:8000"
            value={backendUrl}
            onChange={(e) => setBackendUrl(e.target.value)}
          />
        </div>
      </header>

      <div className="grid">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
              <Sliders size={18} color="#818cf8" />
              <h2 style={{ margin: 0, fontSize: '1.1rem' }}>Komposisi &amp; Lirik</h2>
            </div>

            <div style={{ marginBottom: 12 }}>
              <label className="label">Mode Symbolic Planning (YuE2)</label>
              <select
                className="select"
                value={cot}
                onChange={(e) => setCot(e.target.value as 'full' | 'melody' | 'off')}
              >
                <option value="full">Full (Melodi + Akor + Tangga Nada)</option>
                <option value="melody">Melody Only (Cocok untuk Cover)</option>
                <option value="off">Direct (Tanpa Symbolic Plan)</option>
              </select>
            </div>

            <div style={{ marginBottom: 12 }}>
              <label className="label">Style / Genre Prompt</label>
              <input
                className="input"
                value={style}
                onChange={(e) => setStyle(e.target.value)}
              />
            </div>

            <div style={{ marginBottom: 14 }}>
              <label className="label">Lirik Lagu</label>
              <textarea
                className="textarea"
                value={lyrics}
                onChange={(e) => setLyrics(e.target.value)}
              />
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <button type="button" className="btn btn-secondary" onClick={handlePlan} disabled={loading}>
                <Sparkles size={16} />
                Buat Tangga Nada (Plan)
              </button>
              <button type="button" className="btn btn-primary" onClick={handleGenerateSong} disabled={loading}>
                <Disc3 size={16} />
                Generate Lagu Penuh
              </button>
            </div>

            <p style={{ marginTop: 12, marginBottom: 0, fontSize: '0.85rem', color: '#a5b4fc' }}>
              {statusMsg}
            </p>
          </div>

          <div className="card">
            <label className="label">Editor Notasi ABC (Edit langsung untuk mengubah tangga nada / akor)</label>
            <textarea
              className="textarea mono"
              style={{ minHeight: 150 }}
              value={abc}
              onChange={(e) => setAbc(e.target.value)}
            />
          </div>

          {audioUrl && (
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                <span className="label" style={{ margin: 0 }}>Audio Hasil Generate (48 kHz FLAC)</span>
                <a href={audioUrl} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
                  <Download size={16} /> Download
                </a>
              </div>
              <audio controls src={audioUrl} style={{ width: '100%' }} />
            </div>
          )}
        </div>

        <ScaleViewer abc={abc} />
      </div>
    </div>
  )
}
