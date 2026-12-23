import { useEffect, useRef, useState } from 'react'
import abcjs from 'abcjs'
import { Play, Square, Music2 } from 'lucide-react'
import { parseAbcMetadata } from '../utils/abcParser'

interface ScaleViewerProps {
  abc: string
}

export function ScaleViewer({ abc }: ScaleViewerProps) {
  const paperRef = useRef<HTMLDivElement | null>(null)
  const synthRef = useRef<abcjs.MidiBuffer | null>(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const meta = parseAbcMetadata(abc)

  useEffect(() => {
    if (!paperRef.current) return
    const visualObj = abcjs.renderAbc(paperRef.current, abc, {
      responsive: 'resize',
      add_classes: true,
      staffwidth: 680,
    })

    return () => {
      if (synthRef.current) {
        synthRef.current.stop()
        synthRef.current = null
      }
      setIsPlaying(false)
      void visualObj
    }
  }, [abc])

  const handleTogglePlay = async () => {
    if (isPlaying && synthRef.current) {
      synthRef.current.stop()
      setIsPlaying(false)
      return
    }

    if (!paperRef.current) return
    const visualObjs = abcjs.renderAbc(paperRef.current, abc, {
      responsive: 'resize',
      staffwidth: 680,
    })
    if (!visualObjs.length) return

    const synth = new abcjs.synth.CreateSynth()
    synthRef.current = synth
    try {
      await synth.init({ visualObj: visualObjs[0] })
      await synth.prime()
      setIsPlaying(true)
      await synth.start()
    } catch {
      setIsPlaying(false)
    }
  }

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Music2 size={20} color="#818cf8" />
          <h2 style={{ margin: 0, fontSize: '1.1rem' }}>Tangga Nada &amp; Partitur</h2>
        </div>
        <button type="button" className="btn btn-secondary" onClick={handleTogglePlay}>
          {isPlaying ? <Square size={16} /> : <Play size={16} />}
          {isPlaying ? 'Stop Synth' : 'Putar Notasi (Synth)'}
        </button>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 14 }}>
        <span className="badge">Kunci / Tangga Nada: <strong>{meta.key}</strong></span>
        <span className="badge">Birama: <strong>{meta.meter}</strong></span>
        <span className="badge">Tempo: <strong>{meta.tempo}</strong></span>
      </div>

      <div style={{ marginTop: 14 }}>
        <span className="label">Nada dalam Tangga Nada ({meta.key}):</span>
        <div className="scale-strip">
          {meta.scaleNotes.map((note, idx) => (
            <span key={`${note}-${idx}`} className="note-pill">
              {idx + 1}. {note}
            </span>
          ))}
        </div>
      </div>

      {meta.chords.length > 0 && (
        <div style={{ marginTop: 14 }}>
          <span className="label">Progresi Akor Terdeteksi:</span>
          <div className="scale-strip">
            {meta.chords.map((chord) => (
              <span key={chord} className="chord-pill">
                {chord}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="sheet-box" ref={paperRef} />
    </div>
  )
}
