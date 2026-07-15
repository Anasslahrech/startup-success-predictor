import { useEffect, useRef, useState, useCallback } from 'react'

const API_BASE = import.meta.env?.VITE_API_URL || 'http://localhost:8000'
const ENROLL_PHOTOS_REQUIRED = 5
const AUTO_LOGIN_INTERVAL_MS = 1500

export default function AdminFaceAuth({ onLoginSuccess }) {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const streamRef = useRef(null)
  const intervalRef = useRef(null)
  const isAnalyzingRef = useRef(false)

  const [mode, setMode] = useState('login')
  const [cameraReady, setCameraReady] = useState(false)
  const [enrollStatus, setEnrollStatus] = useState(null)
  const [capturedPhotos, setCapturedPhotos] = useState([])
  const [message, setMessage] = useState(null)
  const [loading, setLoading] = useState(false)
  const [scanStatus, setScanStatus] = useState('waiting')

  useEffect(() => {
    fetch(`${API_BASE}/api/admin/status`)
      .then((r) => r.json())
      .then(setEnrollStatus)
      .catch(() => setEnrollStatus({ enrolled: false }))
  }, [])

  useEffect(() => {
    startCamera()
    return () => {
      stopAutoLogin()
      stopCamera()
    }
  }, [])

  useEffect(() => {
    if (cameraReady && enrollStatus?.enrolled && mode === 'login') {
      startAutoLogin()
    } else {
      stopAutoLogin()
    }
    return () => stopAutoLogin()
  }, [cameraReady, enrollStatus, mode])

  async function startCamera() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'user' },
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
        setCameraReady(true)
      }
    } catch {
      setMessage({ type: 'error', text: "Impossible d'accéder à la webcam." })
    }
  }

  function stopCamera() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    setCameraReady(false)
  }

  function capturePhoto() {
    if (!videoRef.current || !canvasRef.current) return null
    const video = videoRef.current
    const canvas = canvasRef.current
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d').drawImage(video, 0, 0)
    return canvas.toDataURL('image/jpeg', 0.85)
  }

  function startAutoLogin() {
    stopAutoLogin()
    intervalRef.current = setInterval(tryAutoLogin, AUTO_LOGIN_INTERVAL_MS)
  }

  function stopAutoLogin() {
    if (intervalRef.current) {
      clearInterval(intervalRef.current)
      intervalRef.current = null
    }
  }

  const tryAutoLogin = useCallback(async () => {
    if (isAnalyzingRef.current) return
    const photo = capturePhoto()
    if (!photo) return

    isAnalyzingRef.current = true
    setScanStatus('scanning')

    try {
      const res = await fetch(`${API_BASE}/api/admin/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ photo }),
      })
      const data = await res.json()

      if (res.ok) {
        setScanStatus('success')
        stopAutoLogin()
        setMessage({
          type: 'success',
          text: `✓ Authentifié — confiance ${Math.round(data.confiance * 100)}%`,
        })
        localStorage.setItem('admin_token', data.access_token)
        setTimeout(() => {
          stopCamera()
          if (onLoginSuccess) onLoginSuccess(data.access_token)
        }, 800)
      } else {
        setScanStatus('waiting')
      }
    } catch {
      setScanStatus('waiting')
    } finally {
      isAnalyzingRef.current = false
    }
  }, [onLoginSuccess])

  function handleCaptureForEnroll() {
    const photo = capturePhoto()
    if (!photo) return
    setCapturedPhotos((prev) => {
      const next = [...prev, photo]
      if (next.length === ENROLL_PHOTOS_REQUIRED) submitEnroll(next)
      return next
    })
  }

  async function submitEnroll(photos) {
    setLoading(true)
    setMessage({ type: 'info', text: 'Extraction des embeddings…' })
    try {
      const res = await fetch(`${API_BASE}/api/admin/enroll`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ photos }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Erreur enroll')
      setMessage({ type: 'success', text: `✓ ${data.message}` })
      setEnrollStatus({ enrolled: true, photos_utilisees: data.photos_utilisees })
      setCapturedPhotos([])
      setMode('login')
    } catch (err) {
      setMessage({ type: 'error', text: err.message })
      setCapturedPhotos([])
    } finally {
      setLoading(false)
    }
  }

  const frameColor = {
    waiting: 'border-white/40',
    scanning: 'border-yellow-400/80',
    success: 'border-green-400',
    failed: 'border-red-400',
  }[scanStatus]

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10 space-y-5">
      <div>
        <p className="text-sm uppercase tracking-wide text-accent font-medium mb-1">
          Authentification Admin
        </p>
        <p className="text-ink/60 text-sm">
          {mode === 'login'
            ? enrollStatus?.enrolled
              ? 'Positionnez votre visage face à la caméra — la connexion est automatique.'
              : "Aucun visage enregistré. Commencez par l'enregistrement."
            : `Enregistrement du visage admin (${capturedPhotos.length}/${ENROLL_PHOTOS_REQUIRED} photos).`}
        </p>
      </div>

      <div className="relative bg-black rounded-xl overflow-hidden aspect-video">
        <video ref={videoRef} className="w-full h-full object-cover" muted playsInline />
        {!cameraReady && (
          <div className="absolute inset-0 flex items-center justify-center text-white/60 text-sm">
            Démarrage de la caméra…
          </div>
        )}

        {cameraReady && mode === 'login' && enrollStatus?.enrolled && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className={`w-52 h-64 rounded-full border-2 transition-colors duration-300 ${frameColor}`} />
            {scanStatus === 'scanning' && (
              <div className="absolute bottom-6 left-0 right-0 flex justify-center">
                <span className="bg-black/50 text-white text-xs px-3 py-1 rounded-full">
                  Analyse en cours…
                </span>
              </div>
            )}
            {scanStatus === 'success' && (
              <div className="absolute bottom-6 left-0 right-0 flex justify-center">
                <span className="bg-green-500/90 text-white text-xs px-3 py-1 rounded-full font-medium">
                  ✓ Visage reconnu
                </span>
              </div>
            )}
            {scanStatus === 'waiting' && cameraReady && (
              <div className="absolute bottom-6 left-0 right-0 flex justify-center">
                <span className="bg-black/50 text-white/70 text-xs px-3 py-1 rounded-full">
                  En attente d'un visage…
                </span>
              </div>
            )}
          </div>
        )}

        {mode === 'enroll' && (
          <div className="absolute bottom-0 left-0 right-0 bg-black/50 px-4 py-3 space-y-2">
            <div className="flex gap-1">
              {Array.from({ length: ENROLL_PHOTOS_REQUIRED }).map((_, i) => (
                <div
                  key={i}
                  className={`flex-1 h-1.5 rounded-full transition-colors ${
                    i < capturedPhotos.length ? 'bg-accent' : 'bg-white/20'
                  }`}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      <canvas ref={canvasRef} className="hidden" />

      {message && (
        <p className={`text-sm text-center ${
          message.type === 'error' ? 'text-red-500' :
          message.type === 'success' ? 'text-green-600' : 'text-ink/60'
        }`}>
          {message.text}
        </p>
      )}

      {mode === 'login' && !enrollStatus?.enrolled && (
        <button
          onClick={() => { setMode('enroll'); setMessage(null) }}
          className="w-full bg-ink text-paper font-medium rounded-lg py-2.5 text-sm hover:bg-accent transition-colors"
        >
          Enregistrer le visage admin
        </button>
      )}

      {mode === 'enroll' && (
        <div className="space-y-3">
          <button
            onClick={handleCaptureForEnroll}
            disabled={loading || capturedPhotos.length >= ENROLL_PHOTOS_REQUIRED || !cameraReady}
            className="w-full bg-ink text-paper font-medium rounded-lg py-2.5 text-sm hover:bg-accent transition-colors disabled:opacity-50"
          >
            📸 Photo {capturedPhotos.length + 1} / {ENROLL_PHOTOS_REQUIRED}
          </button>
          <button
            onClick={() => { setMode('login'); setCapturedPhotos([]); setMessage(null) }}
            className="w-full text-xs text-ink/40 hover:text-ink/70 transition-colors"
          >
            ← Retour
          </button>
        </div>
      )}

      {mode === 'login' && enrollStatus?.enrolled && (
        <button
          onClick={() => { setMode('enroll'); setCapturedPhotos([]); setMessage(null) }}
          className="w-full text-xs text-ink/40 hover:text-ink/70 transition-colors"
        >
          Ré-enregistrer le visage
        </button>
      )}
    </div>
  )
}
