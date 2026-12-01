import React, { useState, useEffect, useRef } from 'react'

const UI_STRINGS = {
  roman_urdu: {
    dashboard: "📊 Dashboard",
    chat: "💬 Kiryana Voice & Chat",
    invoice: "🧾 Invoice Scanner",
    udhaar: "📒 Udhaar Khata",
    po: "📦 Purchase Orders",
    todaySales: "Aaj Ki Bikri",
    estimatedProfit: "Takhmeena Munafa",
    lowStockItems: "Kam Stock Items",
    totalUdhaar: "Kul Baqaya Udhaar",
    dailySummary: "DukaanSaathi Daily Summary (خلاصہ)",
    topSellers: "Zyada Bikne Wali Items",
    loadDemo: "🧪 Load Demo Data",
    lockShop: "🔒 Lock Shop",
    unlockShop: "🔓 Unlocked",
    refresh: "Taaza Karein",
    item: "Item",
    soldQty: "Bikri Quantity",
    revenue: "Kul Raqam",
    profit: "Munafa"
  },
  urdu: {
    dashboard: "📊 ڈیش بورڈ",
    chat: "💬 وائس اور چیٹ",
    invoice: "🧾 انوائس اسکینر",
    udhaar: "📒 ادھار کھاتہ",
    po: "📦 پرچیز آرڈرز",
    todaySales: "آج کی کل فروخت",
    estimatedProfit: "تخمینہ منافع",
    lowStockItems: "کم اسٹاک اشیاء",
    totalUdhaar: "کل بقایا ادھار",
    dailySummary: "دکان ساتھی کا روزانہ خلاصہ",
    topSellers: "زیادہ فروخت ہونے والی اشیاء",
    loadDemo: "🧪 ڈیمو ڈیٹا لوڈ کریں",
    lockShop: "🔒 دکان لاک کریں",
    unlockShop: "🔓 غیر مقفل",
    refresh: "تازہ کریں",
    item: "چیز",
    soldQty: "فروخت مقدار",
    revenue: "کل رقم",
    profit: "منافع"
  },
  english: {
    dashboard: "📊 Dashboard",
    chat: "💬 Voice & Chat",
    invoice: "🧾 Invoice Scanner",
    udhaar: "📒 Udhaar Ledger",
    po: "📦 Purchase Orders",
    todaySales: "Today's Sales",
    estimatedProfit: "Estimated Profit",
    lowStockItems: "Low Stock Items",
    totalUdhaar: "Total Outstanding",
    dailySummary: "DukaanSaathi Daily Summary",
    topSellers: "Top Selling Items",
    loadDemo: "🧪 Load Demo Data",
    lockShop: "🔒 Lock Shop",
    unlockShop: "🔓 Unlocked",
    refresh: "Refresh",
    item: "Item",
    soldQty: "Sold Qty",
    revenue: "Revenue",
    profit: "Profit"
  }
}

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard') // 'dashboard' | 'chat' | 'invoice' | 'udhaar' | 'purchase-orders'
  const [health, setHealth] = useState({ status: 'Connecting...', firestore: 'pending' })
  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: 'Salam! Main DukaanSaathi hoon. Stock check karna ho, sale likhni ho, ya wholesale invoice scan karni ho, bataiye.'
    }
  ])
  const [activities, setActivities] = useState([])
  const [inputVal, setInputVal] = useState('')
  const [loading, setLoading] = useState(false)
  const [items, setItems] = useState([])
  const chatEndRef = useRef(null)

  // Voice & Audio Recording States (Phase 4 & Fix)
  const DEBUG = false // Set true to inspect audio playback and chunks
  const [isRecording, setIsRecording] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [micError, setMicError] = useState(null)
  const [debugPlaybackUrl, setDebugPlaybackUrl] = useState(null)
  const [debugLog, setDebugLog] = useState(null)
  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const recordingTimerRef = useRef(null)

  // Invoice Intake States (Phase 3)
  const [invoiceLoading, setInvoiceLoading] = useState(false)
  const [extractedInvoice, setExtractedInvoice] = useState(null)
  const [editableLines, setEditableLines] = useState([])
  const [confirmStatus, setConfirmStatus] = useState(null)
  const fileInputRef = useRef(null)

  // Udhaar & Customer Khata States (Phase 5)
  const [customers, setCustomers] = useState([])
  const [selectedCustomer, setSelectedCustomer] = useState(null)
  const [modalType, setModalType] = useState(null) // 'udhaar' | 'payment' | 'history' | 'reminder' | null
  const [amountInput, setAmountInput] = useState('')
  const [noteInput, setNoteInput] = useState('')
  const [customerSearch, setCustomerSearch] = useState('')
  const [actionLoading, setActionLoading] = useState(false)
  const [copiedReminder, setCopiedReminder] = useState(false)
  const [reminderLang, setReminderLang] = useState('roman_urdu')
  const [reminderDraft, setReminderDraft] = useState(null)

  // Purchase Orders & Stock Forecast States (Phase 6)
  const [purchaseOrders, setPurchaseOrders] = useState([])
  const [stockForecast, setStockForecast] = useState(null)
  const [poLoading, setPoLoading] = useState(false)

  // Dashboard, PIN & Language States (Phase 7)
  const [currentLanguage, setCurrentLanguage] = useState('roman_urdu')
  const [isLocked, setIsLocked] = useState(false)
  const [pinModalOpen, setPinModalOpen] = useState(false)
  const [pinInput, setPinInput] = useState('')
  const [pinError, setPinError] = useState('')
  const [dashboardData, setDashboardData] = useState(null)
  const [dashboardLoading, setDashboardLoading] = useState(false)
  const [dashboardError, setDashboardError] = useState(null)
  const [demoToast, setDemoToast] = useState(null)

  const quickPrompts = [
    "Ali ne 500 ka udhaar liya",
    "Ali ne 200 de diye",
    "Ali ka kitna baqaya hai",
    "Ali R ka kitna baqaya hai",
    "do kilo cheeni bik gayi",
    "atta kitna bacha hai?",
    "sab se kam stock kis cheez ka hai?"
  ]

  const voiceSamplePrompts = [
    { label: '🎙️ "do kilo cheeni bik gayi"', file: 'cheeni_sale.wav' },
    { label: '🎙️ "آٹے کی دو بوریاں آئی ہیں"', file: 'atta_boriyan.wav' },
    { label: '🎙️ "Ali ka kitna baqaya hai"', file: 'ali_baqaya.wav' }
  ]

  const isUrduText = (text) => /[\u0600-\u06FF]/.test(text || '')

  const fetchItems = () => {
    fetch('/api/items')
      .then(res => res.json())
      .then(data => {
        if (data.items) setItems(data.items)
      })
      .catch(() => {})
  }

  const fetchCustomers = () => {
    fetch('/api/customers')
      .then(res => res.json())
      .then(data => {
        if (data.customers) setCustomers(data.customers)
      })
      .catch(() => {})
  }

  const fetchStockForecast = () => {
    fetch('/api/stock-forecast')
      .then(res => res.json())
      .then(data => {
        if (data.success) setStockForecast(data)
      })
      .catch(() => {})
  }

  const fetchPurchaseOrders = () => {
    fetch('/api/purchase-orders')
      .then(res => res.json())
      .then(data => {
        if (data.purchase_orders) setPurchaseOrders(data.purchase_orders)
      })
      .catch(() => {})
  }

  const fetchLogs = () => {
    fetch('/api/logs')
      .then(res => res.json())
      .then(data => {
        if (data.logs && data.logs.length > 0) {
          setActivities(prev => prev.length === 0 ? data.logs : prev)
        }
      })
      .catch(() => {})
  }

  const fetchDashboard = () => {
    setDashboardLoading(true)
    setDashboardError(null)
    fetch('/api/dashboard')
      .then(res => {
        if (!res.ok) throw new Error('Dashboard data load nahi ho saka.')
        return res.json()
      })
      .then(data => {
        setDashboardData(data)
      })
      .catch(err => {
        setDashboardError(err.message)
      })
      .finally(() => {
        setDashboardLoading(false)
      })
  }

  const handleLoadDemoData = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/demo/load', { method: 'POST' })
      const data = await res.json()
      if (data.success) {
        setDemoToast("✓ Demo data loaded: 15kg Cheeni sold, low stock PO drafted, Ali udhaar set!")
        setTimeout(() => setDemoToast(null), 4000)
        fetchDashboard()
        fetchItems()
        fetchCustomers()
        fetchStockForecast()
        fetchPurchaseOrders()
        fetchLogs()
      }
    } catch (err) {
      alert("Demo data load karne mein khata: " + err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyPin = async (e) => {
    if (e) e.preventDefault()
    try {
      const res = await fetch('/api/verify-pin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: pinInput })
      })
      const data = await res.json()
      if (data.valid) {
        setIsLocked(false)
        setPinModalOpen(false)
        setPinInput('')
        setPinError('')
      } else {
        setPinError(data.message || 'Ghalat PIN. Default PIN: 1234')
      }
    } catch (err) {
      setPinError('Connection error: ' + err.message)
    }
  }

  useEffect(() => {
    fetch('/health')
      .then(res => res.json())
      .then(data => setHealth(data))
      .catch(() => setHealth({ status: 'Offline', firestore: 'disconnected' }))

    fetchDashboard()
    fetchItems()
    fetchCustomers()
    fetchLogs()
    fetchStockForecast()
    fetchPurchaseOrders()
  }, [])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Helper to pick supported mimeType across Chrome, Firefox, Safari, and iOS
  const pickSupportedMimeType = () => {
    if (typeof MediaRecorder === 'undefined') return ''
    const candidates = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/mp4',
      'audio/aac',
      'audio/ogg'
    ]
    for (const mime of candidates) {
      if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(mime)) {
        return mime
      }
    }
    return ''
  }

  const stopRecording = () => {
    if (recordingTimerRef.current) {
      clearTimeout(recordingTimerRef.current)
      recordingTimerRef.current = null
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
    }
    setIsRecording(false)
  }

  // Phase 4: Audio Recording and Mic Toggle with Step 2 Robust Pipeline
  const toggleRecording = async () => {
    setMicError(null)

    if (isRecording) {
      stopRecording()
      return
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setMicError('Microphone not supported on this browser. (اس براؤزر میں مائیک سپورٹ نہیں ہے)')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      audioChunksRef.current = []

      const chosenMime = pickSupportedMimeType()
      const options = chosenMime ? { mimeType: chosenMime } : {}
      const recorder = new MediaRecorder(stream, options)
      mediaRecorderRef.current = recorder

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          audioChunksRef.current.push(e.data)
        }
      }

      recorder.onstop = async () => {
        // Stop all stream tracks on stop
        stream.getTracks().forEach(track => track.stop())
        const mime = recorder.mimeType || chosenMime || 'audio/webm'
        const audioBlob = new Blob(audioChunksRef.current, { type: mime })

        if (DEBUG) {
          const playbackUrl = URL.createObjectURL(audioBlob)
          setDebugPlaybackUrl(playbackUrl)
          setDebugLog({
            mimeType: mime,
            chunksCount: audioChunksRef.current.length,
            blobSizeBytes: audioBlob.size
          })
        }

        if (audioBlob.size < 1024) {
          setMicError('Audio is too short or empty. Please speak again. (آواز بہت مختصر ہے، دوبارہ بولیں)')
          return
        }

        await sendAudioForTranscription(audioBlob, mime)
      }

      // Use rec.start(250) so data is emitted in chunks
      recorder.start(250)
      setIsRecording(true)

      // Cap recording at 30 seconds
      recordingTimerRef.current = setTimeout(() => {
        if (recorder.state === 'recording') {
          stopRecording()
        }
      }, 30000)

    } catch (err) {
      setIsRecording(false)
      console.error('getUserMedia error:', err)
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setMicError('Microphone access was denied. Please allow microphone permissions in your browser. (مائیکروفون کی اجازت نہیں ملی۔ براؤزر کی سیٹنگز میں اجازت دیں)')
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        setMicError('No microphone found on this device. (کوئی مائیکروفون نہیں ملا۔ مائیک چیک کریں)')
      } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
        setMicError('Microphone is busy or could not be accessed. (مائیکروفون کسی اور ایپ میں استعمال ہو رہا ہے)')
      } else {
        setMicError(`Audio error: ${err.message}`)
      }
    }
  }

  // Send recorded audio to backend /api/transcribe
  const sendAudioForTranscription = async (audioBlob, mimeType) => {
    setTranscribing(true)
    const formData = new FormData()
    const ext = (mimeType && mimeType.includes('mp4')) ? 'mp4' : 'webm'
    formData.append('file', audioBlob, `voice_input.${ext}`)

    const backendUrl = import.meta.env.VITE_API_URL || ''
    const endpoint = `${backendUrl}/api/transcribe`

    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        body: formData
      })
      const data = await res.json()
      if (res.ok && data.transcript) {
        // Put in editable box, wait for user to tap Send
        setInputVal(data.transcript)
      } else if (data.error === 'empty_audio' || data.error) {
        setMicError(data.message || 'Empty audio recorded. Please speak and record again.')
      }
    } catch (err) {
      setMicError('Audio transcription upload failed: ' + err.message)
    } finally {
      setTranscribing(false)
    }
  }

  // Load sample voice transcript into editable box
  const handleSampleVoice = async (sampleFile) => {
    setTranscribing(true)
    setMicError(null)
    try {
      const res = await fetch(`/api/transcribe/sample?sample_name=${encodeURIComponent(sampleFile)}`, {
        method: 'POST'
      })
      const data = await res.json()
      if (data.transcript) {
        // Put in editable box, wait for user to tap Send
        setInputVal(data.transcript)
      }
    } catch (err) {
      setMicError('Sample audio transcription failed: ' + err.message)
    } finally {
      setTranscribing(false)
    }
  }

  // Send message to /chat only when user taps Send
  const handleSend = async (messageToSend) => {
    const text = (messageToSend || inputVal).trim()
    if (!text || loading) return

    setInputVal('')
    setMessages(prev => [...prev, { sender: 'user', text }])
    setLoading(true)

    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
      })
      const data = await res.json()

      setMessages(prev => [...prev, { sender: 'assistant', text: data.reply }])

      if (data.activities && data.activities.length > 0) {
        setActivities(prev => [...data.activities, ...prev])
      }

      fetchDashboard()
      fetchItems()
      fetchCustomers()
      fetchStockForecast()
      fetchPurchaseOrders()
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { sender: 'assistant', text: 'Server se rabta nahi ho saka. Barah-e-karam check karein.' }
      ])
    } finally {
      setLoading(false)
    }
  }

  // Invoice Handlers (Phase 3)
  const handleFileUpload = async (file) => {
    if (!file) return
    setInvoiceLoading(true)
    setConfirmStatus(null)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const res = await fetch('/api/invoices/upload', {
        method: 'POST',
        body: formData
      })
      const data = await res.json()
      setExtractedInvoice(data)
      setEditableLines(data.line_items || [])
    } catch (err) {
      alert('Invoice upload failed: ' + err.message)
    } finally {
      setInvoiceLoading(false)
    }
  }

  const handleTestSample = async (sampleName) => {
    setInvoiceLoading(true)
    setConfirmStatus(null)
    try {
      const res = await fetch(`/api/invoices/test-sample?sample_name=${encodeURIComponent(sampleName)}`, {
        method: 'POST'
      })
      const data = await res.json()
      setExtractedInvoice(data)
      setEditableLines(data.line_items || [])
    } catch (err) {
      alert('Sample test failed: ' + err.message)
    } finally {
      setInvoiceLoading(false)
    }
  }

  const handleLineChange = (index, field, value) => {
    const updated = [...editableLines]
    updated[index] = { ...updated[index], [field]: value }
    setEditableLines(updated)
  }

  const handleToggleCreateNew = (index) => {
    const updated = [...editableLines]
    updated[index] = { ...updated[index], create_new: !updated[index].create_new }
    setEditableLines(updated)
  }

  const handleConfirmInvoice = async () => {
    if (!extractedInvoice) return
    setInvoiceLoading(true)
    try {
      const res = await fetch('/api/invoices/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          invoice_id: extractedInvoice.invoice_id,
          confirmed_lines: editableLines
        })
      })
      const data = await res.json()
      setConfirmStatus(data)
      fetchDashboard()
      fetchItems()
      fetchLogs()
    } catch (err) {
      alert('Confirmation failed: ' + err.message)
    } finally {
      setInvoiceLoading(false)
    }
  }

  // Purchase Order Handlers (Phase 6)
  const handleDraftPO = async () => {
    setPoLoading(true)
    try {
      const res = await fetch('/api/purchase-orders/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      })
      const data = await res.json()
      if (data.success) {
        fetchPurchaseOrders()
        fetchStockForecast()
        fetchLogs()
      }
    } catch (err) {
      alert('Draft PO failed: ' + err.message)
    } finally {
      setPoLoading(false)
    }
  }

  const handleApprovePO = async (poId) => {
    setPoLoading(true)
    try {
      const res = await fetch(`/api/purchase-orders/${poId}/approve`, {
        method: 'POST'
      })
      const data = await res.json()
      if (res.ok) {
        fetchPurchaseOrders()
        fetchDashboard()
        fetchLogs()
      } else {
        alert(data.detail || 'Error approving PO')
      }
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setPoLoading(false)
    }
  }

  const handleRejectPO = async (poId) => {
    setPoLoading(true)
    try {
      const res = await fetch(`/api/purchase-orders/${poId}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Shopkeeper ne reject kiya' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchPurchaseOrders()
        fetchDashboard()
        fetchLogs()
      } else {
        alert(data.detail || 'Error rejecting PO')
      }
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setPoLoading(false)
    }
  }

  // Customer Khata Handlers (Phase 5)
  const handleCustomerUdhaar = async () => {
    if (!selectedCustomer || !amountInput || actionLoading) return
    setActionLoading(true)
    try {
      const res = await fetch(`/api/customers/${selectedCustomer.id}/udhaar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ amount: parseFloat(amountInput), note: noteInput || 'Dukaan udhaar' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchCustomers()
        fetchDashboard()
        fetchLogs()
        setModalType(null)
        setAmountInput('')
        setNoteInput('')
      } else {
        alert(data.detail || 'Error recording udhaar')
      }
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  const handleCustomerPayment = async () => {
    if (!selectedCustomer || !amountInput || actionLoading) return
    setActionLoading(true)
    try {
      const res = await fetch(`/api/customers/${selectedCustomer.id}/payment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ amount: parseFloat(amountInput), note: noteInput || 'Baqaya wasool' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchCustomers()
        fetchDashboard()
        fetchLogs()
        setModalType(null)
        setAmountInput('')
        setNoteInput('')
      } else {
        alert(data.detail || 'Error recording payment')
      }
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  const openReminderModal = async (cust, lang = 'roman_urdu') => {
    setSelectedCustomer(cust)
    setReminderLang(lang)
    setCopiedReminder(false)
    setModalType('reminder')
    setActionLoading(true)
    try {
      const res = await fetch(`/api/customers/${cust.id}/reminder`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language: lang })
      })
      const data = await res.json()
      setReminderDraft(data)
    } catch (err) {
      alert('Error drafting reminder: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  const switchReminderLang = async (lang) => {
    if (!selectedCustomer) return
    setReminderLang(lang)
    setCopiedReminder(false)
    setActionLoading(true)
    try {
      const res = await fetch(`/api/customers/${selectedCustomer.id}/reminder`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language: lang })
      })
      const data = await res.json()
      setReminderDraft(data)
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  const copyReminderToClipboard = () => {
    if (!reminderDraft?.reminder_text) return
    navigator.clipboard.writeText(reminderDraft.reminder_text)
    setCopiedReminder(true)
    setTimeout(() => setCopiedReminder(false), 2500)
  }

  const t = UI_STRINGS[currentLanguage] || UI_STRINGS.roman_urdu

  return (
    <div className="container">
      {/* Toast Notification */}
      {demoToast && (
        <div style={{ background: '#059669', color: '#fff', padding: '10px 16px', borderRadius: '10px', marginBottom: '14px', fontSize: '13px', fontWeight: 600, display: 'flex', justifyContent: 'space-between', alignItems: 'center', boxShadow: '0 4px 12px rgba(5,150,105,0.4)' }}>
          <span>{demoToast}</span>
          <button onClick={() => setDemoToast(null)} style={{ background: 'transparent', border: 'none', color: '#fff', cursor: 'pointer', fontWeight: 700 }}>✕</button>
        </div>
      )}

      {/* Top Header */}
      <header className="header">
        <div className="logo-section">
          <h1>🏪 DukaanSaathi <span className="urdu">دکان ساتھی</span></h1>
          <p>Pakistani Kiryana Shop Smart Assistant • Voice Mic, Roman Urdu & Multimodal Scanner</p>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
          {/* Language Toggle */}
          <div className="lang-toggle-group">
            <button
              className={`lang-btn ${currentLanguage === 'roman_urdu' ? 'active' : ''}`}
              onClick={() => setCurrentLanguage('roman_urdu')}
              title="Roman Urdu"
            >
              Roman
            </button>
            <button
              className={`lang-btn ${currentLanguage === 'urdu' ? 'active' : ''}`}
              onClick={() => setCurrentLanguage('urdu')}
              title="اردو"
            >
              اردو
            </button>
            <button
              className={`lang-btn ${currentLanguage === 'english' ? 'active' : ''}`}
              onClick={() => setCurrentLanguage('english')}
              title="English"
            >
              EN
            </button>
          </div>

          {/* Shop PIN Lock Toggle */}
          <button
            className={`action-btn ${isLocked ? 'action-btn-primary' : ''}`}
            style={{ padding: '6px 12px', fontSize: '12px' }}
            onClick={() => {
              if (isLocked) {
                setPinModalOpen(true)
              } else {
                setIsLocked(true)
              }
            }}
            title={isLocked ? "Unlock shop" : "Lock shop counter"}
          >
            {isLocked ? '🔒 Locked' : '🔓 PIN: 1234'}
          </button>

          {/* Load Demo Data Button */}
          <button
            className="action-btn action-btn-success"
            style={{ padding: '6px 14px', fontSize: '12px', fontWeight: 700 }}
            onClick={handleLoadDemoData}
            disabled={loading}
          >
            {loading ? 'Loading...' : t.loadDemo}
          </button>

          <span className={`badge ${health.status === 'OK' ? 'badge-success' : 'badge-warning'}`}>
            ● {health.status}
          </span>
        </div>
      </header>

      {/* Shopkeeper PIN Lock Modal */}
      {(isLocked || pinModalOpen) && (
        <div className="modal-overlay" style={{ zIndex: 9999 }}>
          <div className="modal-content" style={{ maxWidth: '360px', textAlign: 'center' }}>
            <div style={{ fontSize: '32px', marginBottom: '8px' }}>🔒</div>
            <h3 style={{ fontSize: '18px', fontWeight: 700, marginBottom: '6px' }}>Shopkeeper PIN Lock</h3>
            <p style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
              Dukaan counter security ke liye PIN darj karein. <br />
              <span style={{ color: '#38bdf8' }}>(Default PIN: 1234)</span>
            </p>

            <form onSubmit={handleVerifyPin}>
              <input
                type="password"
                maxLength={6}
                placeholder="PIN enter karein..."
                value={pinInput}
                onChange={(e) => {
                  setPinInput(e.target.value)
                  setPinError('')
                }}
                style={{ width: '100%', textAlign: 'center', fontSize: '24px', letterSpacing: '6px', background: '#0f172a', border: '1px solid var(--border)', color: '#fff', borderRadius: '10px', padding: '12px', marginBottom: '10px' }}
                autoFocus
              />

              {pinError && (
                <div style={{ color: '#fb7185', fontSize: '12px', marginBottom: '12px' }}>
                  ⚠️ {pinError}
                </div>
              )}

              {/* Number keypad for touch screens */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', marginBottom: '14px' }}>
                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 'C', 0, '←'].map((keyVal, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="action-btn"
                    style={{ padding: '12px', fontSize: '16px', fontWeight: 700 }}
                    onClick={() => {
                      if (keyVal === 'C') setPinInput('')
                      else if (keyVal === '←') setPinInput(prev => prev.slice(0, -1))
                      else setPinInput(prev => (prev + keyVal).slice(0, 6))
                    }}
                  >
                    {keyVal}
                  </button>
                ))}
              </div>

              <button
                type="submit"
                className="confirm-btn"
                style={{ width: '100%', justifyContent: 'center', padding: '12px' }}
              >
                🔓 Unlock Shop
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Tabs Navigation */}
      <nav className="tabs-nav">
        <button
          className={`tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
          onClick={() => setActiveTab('dashboard')}
        >
          {t.dashboard}
        </button>
        <button
          className={`tab-btn ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          {t.chat}
        </button>
        <button
          className={`tab-btn ${activeTab === 'invoice' ? 'active' : ''}`}
          onClick={() => setActiveTab('invoice')}
        >
          {t.invoice}
        </button>
        <button
          className={`tab-btn ${activeTab === 'udhaar' ? 'active' : ''}`}
          onClick={() => setActiveTab('udhaar')}
        >
          {t.udhaar}
        </button>
        <button
          className={`tab-btn ${activeTab === 'purchase-orders' ? 'active' : ''}`}
          onClick={() => setActiveTab('purchase-orders')}
        >
          {t.po}
        </button>
      </nav>

      {/* TAB 0: Executive Dashboard (Phase 7) */}
      {activeTab === 'dashboard' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Loading State */}
          {dashboardLoading && (
            <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid #0284c7', borderRadius: '12px', padding: '12px 18px', color: '#38bdf8', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span className="pulsing-dot" /> Dukaan metrics load ho rahe hain...
            </div>
          )}

          {/* Error State with Retry Button */}
          {dashboardError && (
            <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid #ef4444', borderRadius: '12px', padding: '12px 18px', color: '#fca5a5', fontSize: '13px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>⚠️ {dashboardError}</span>
              <button onClick={fetchDashboard} className="action-btn" style={{ padding: '4px 10px', fontSize: '12px' }}>
                Retry
              </button>
            </div>
          )}

          {/* KPI Metrics Row */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">💰 {t.todaySales}</span>
              <span className="kpi-value" style={{ color: '#4ade80' }}>
                Rs. {(dashboardData?.today_sales || 0).toLocaleString()}
              </span>
              <span style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>
                {dashboardData?.sales_count || 0} sales transactions recorded
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">📈 {t.estimatedProfit}</span>
              <span className="kpi-value" style={{ color: '#38bdf8' }}>
                Rs. {(dashboardData?.estimated_profit || 0).toLocaleString()}
              </span>
              <span style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>
                Margin after wholesale cost deduction
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">⚠️ {t.lowStockItems}</span>
              <span className="kpi-value" style={{ color: (dashboardData?.critical_items_count || 0) > 0 ? '#fb7185' : '#fbbf24' }}>
                {dashboardData?.low_stock_count || 0}
              </span>
              <span style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>
                {dashboardData?.critical_items_count || 0} critical priority reorders
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">📒 {t.totalUdhaar}</span>
              <span className="kpi-value" style={{ color: '#fb7185' }}>
                Rs. {(dashboardData?.total_udhaar || 0).toLocaleString()}
              </span>
              <span style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>
                Across {dashboardData?.udhaar_customers_count || 0} customer accounts
              </span>
            </div>
          </div>

          {/* Agent Daily Summary Box */}
          <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ fontSize: '20px' }}>🤖</span>
                <h3 style={{ fontSize: '16px', fontWeight: 700 }}>{t.dailySummary}</h3>
              </div>
              <button
                onClick={fetchDashboard}
                style={{ background: 'transparent', border: '1px solid #475569', color: '#94a3b8', borderRadius: '8px', padding: '4px 12px', fontSize: '12px', cursor: 'pointer' }}
              >
                🔄 {t.refresh}
              </button>
            </div>

            <div
              className={`reminder-box ${currentLanguage === 'urdu' ? 'urdu-text' : ''}`}
              dir={currentLanguage === 'urdu' ? 'rtl' : 'ltr'}
              style={{ margin: '0', background: 'rgba(15, 23, 42, 0.7)', borderColor: '#38bdf8' }}
            >
              {currentLanguage === 'urdu'
                ? dashboardData?.daily_summary?.urdu || "آج کا خلاصہ تیار ہو رہا ہے۔"
                : dashboardData?.daily_summary?.roman_urdu || "Aaj ka daily summary tayyar ho raha hai..."}
            </div>
          </div>

          {/* Top Sellers Table & Quick Action Shortcuts */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '20px' }}>
            {/* Left: Top Sellers Table */}
            <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '20px' }}>
              <h3 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                🏆 {t.topSellers}
              </h3>

              {(!dashboardData?.top_sellers || dashboardData.top_sellers.length === 0) ? (
                <div style={{ padding: '30px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
                  <p>Koi sales record nahi mila.</p>
                  <p style={{ marginTop: '6px', fontSize: '11px' }}>
                    Sale likhne ke liye chat tab use karein ya "Load Demo Data" button dabayein.
                  </p>
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="invoice-table" style={{ marginTop: '0' }}>
                    <thead>
                      <tr>
                        <th>{t.item}</th>
                        <th>{t.soldQty}</th>
                        <th>{t.revenue}</th>
                        <th>{t.profit}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {dashboardData.top_sellers.map((item, idx) => (
                        <tr key={idx}>
                          <td>
                            <strong>{item.name}</strong>
                            <div style={{ fontSize: '11px', color: '#94a3b8' }}>{item.urdu_name}</div>
                          </td>
                          <td style={{ fontWeight: 600 }}>{item.quantity} {item.unit}</td>
                          <td style={{ color: '#4ade80', fontWeight: 600 }}>Rs. {item.revenue?.toLocaleString()}</td>
                          <td style={{ color: '#38bdf8', fontWeight: 600 }}>Rs. {item.profit?.toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Right: Quick Operational Shortcuts */}
            <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <h3 style={{ fontSize: '15px', fontWeight: 700 }}>⚡ Dukaan Shortcuts</h3>
              
              <div
                className="shortcut-card"
                onClick={() => setActiveTab('chat')}
                style={{ background: '#0f172a', border: '1px solid var(--border)', borderRadius: '12px', padding: '12px 14px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px' }}
              >
                <span style={{ fontSize: '24px' }}>🎤</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px' }}>Voice & Chat Assistant</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Bol kar sale likhen ya hisaab poochein</div>
                </div>
              </div>

              <div
                className="shortcut-card"
                onClick={() => setActiveTab('invoice')}
                style={{ background: '#0f172a', border: '1px solid var(--border)', borderRadius: '12px', padding: '12px 14px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px' }}
              >
                <span style={{ fontSize: '24px' }}>🧾</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px' }}>Scan Wholesale Invoice</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Parcha scan karein aur stock add karein</div>
                </div>
              </div>

              <div
                className="shortcut-card"
                onClick={() => setActiveTab('udhaar')}
                style={{ background: '#0f172a', border: '1px solid var(--border)', borderRadius: '12px', padding: '12px 14px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px' }}
              >
                <span style={{ fontSize: '24px' }}>📒</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px' }}>Udhaar & Wasooli Khata</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Gahakon ka baqaya check karein</div>
                </div>
              </div>

              <div
                className="shortcut-card"
                onClick={() => setActiveTab('purchase-orders')}
                style={{ background: '#0f172a', border: '1px solid var(--border)', borderRadius: '12px', padding: '12px 14px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '12px' }}
              >
                <span style={{ fontSize: '24px' }}>📦</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px' }}>Purchase Orders & Forecast</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Reorder review aur approve karein</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 1: Chat, Voice Mic & Live Agent Activity */}
      {activeTab === 'chat' && (
        <div className="main-layout">
          {/* Left: Chat Screen */}
          <div className="panel">
            <div className="panel-header">
              <div className="panel-title">
                <span>💬 Kiryana Assistant</span>
              </div>
              <span style={{ fontSize: '12px', color: '#94a3b8' }}>Voice & Urdu RTL Enabled</span>
            </div>

            {/* Chat Messages */}
            <div className="chat-messages">
              {messages.map((m, idx) => {
                const isUrdu = isUrduText(m.text)
                return (
                  <div
                    key={idx}
                    className={`message-bubble ${m.sender === 'user' ? 'message-user' : 'message-assistant'} ${isUrdu ? 'urdu-text' : ''}`}
                    dir={isUrdu ? 'rtl' : 'ltr'}
                  >
                    {m.text}
                  </div>
                )
              })}
              {loading && (
                <div className="message-bubble message-assistant" style={{ fontStyle: 'italic', opacity: 0.8 }}>
                  DukaanSaathi hisaab kar raha hai...
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            {/* Mic Permission / Error Alert */}
            {micError && (
              <div style={{ background: 'rgba(239, 68, 68, 0.15)', borderTop: '1px solid #ef4444', padding: '8px 14px', fontSize: '12px', color: '#fca5a5', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>⚠️ {micError}</span>
                <button onClick={() => setMicError(null)} style={{ background: 'transparent', border: 'none', color: '#fca5a5', cursor: 'pointer', fontWeight: 'bold' }}>✕</button>
              </div>
            )}

            {/* Listening Indicator */}
            {isRecording && (
              <div className="listening-banner">
                <span>
                  <span className="pulsing-dot" />
                  🔴 Sun raha hai... (Listening) - Bolne ke baad Mic dobara tap karein
                </span>
                <span style={{ fontSize: '11px', color: '#cbd5e1' }}>Recording Audio...</span>
              </div>
            )}

            {/* Step 1 Temporary Playback & Debug Section (hidden when DEBUG=false) */}
            {DEBUG && debugPlaybackUrl && (
              <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid #0284c7', borderRadius: '8px', margin: '8px 16px', padding: '10px 14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>
                    🔍 Step 1 Debug: Play back recorded audio
                  </span>
                  <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                    {debugLog?.blobSizeBytes || 0} bytes ({debugLog?.chunksCount || 0} chunks, {debugLog?.mimeType || 'unknown'})
                  </span>
                </div>
                <audio controls src={debugPlaybackUrl} style={{ width: '100%', height: '36px' }} />
              </div>
            )}

            {transcribing && (
              <div style={{ background: 'rgba(56, 189, 248, 0.15)', padding: '8px 16px', fontSize: '13px', color: '#38bdf8' }}>
                ⚡ Audio transcribe ho rahi hai (Urdu / Roman Urdu)...
              </div>
            )}

            {/* Voice Sample Test Buttons (Phase 4 Queries) */}
            <div className="chips-container" style={{ background: 'rgba(15, 23, 42, 0.4)', borderTop: '1px solid #334155' }}>
              <span style={{ fontSize: '11px', color: '#94a3b8', alignSelf: 'center', marginRight: '4px' }}>
                Test Audio:
              </span>
              {voiceSamplePrompts.map((vp, i) => (
                <button
                  key={i}
                  className="chip"
                  style={{ borderColor: '#38bdf8', color: '#e0f2fe' }}
                  onClick={() => handleSampleVoice(vp.file)}
                  disabled={loading || transcribing}
                >
                  {vp.label}
                </button>
              ))}
            </div>

            {/* Quick Text Chips */}
            <div className="chips-container">
              {quickPrompts.map((p, i) => (
                <button key={i} className="chip" onClick={() => setInputVal(p)} disabled={loading}>
                  {p}
                </button>
              ))}
            </div>

            {/* Chat Input Area with Mic Button & Editable Box */}
            <form
              className="chat-input-area"
              onSubmit={(e) => {
                e.preventDefault()
                handleSend()
              }}
            >
              {/* Mic Button */}
              <button
                type="button"
                className={`mic-btn ${isRecording ? 'recording' : ''}`}
                onClick={toggleRecording}
                title={isRecording ? "Stop recording" : "Record audio voice input"}
                disabled={loading || transcribing}
              >
                {isRecording ? '⏹' : '🎤'}
              </button>

              {/* Editable Transcript Input Box */}
              <input
                type="text"
                className="chat-input"
                placeholder="Shopkeeper bolen ya likhen (e.g. 2 kilo cheeni bik gayi)..."
                value={inputVal}
                dir={isUrduText(inputVal) ? 'rtl' : 'ltr'}
                onChange={(e) => setInputVal(e.target.value)}
                disabled={loading}
              />

              {/* Explicit Send Button */}
              <button
                type="submit"
                className="send-btn"
                disabled={loading || !inputVal.trim()}
              >
                Bhejo
              </button>
            </form>
          </div>

          {/* Right: Live Agent Activity Panel */}
          <div className="panel">
            <div className="panel-header">
              <div className="panel-title">
                <span>⚡ Live Agent Activity Panel</span>
              </div>
              <span style={{ fontSize: '12px', color: '#38bdf8', fontWeight: 600 }}>
                {activities.length} Events
              </span>
            </div>

            <div className="activity-list">
              {activities.length === 0 ? (
                <div style={{ textAlign: 'center', color: '#64748b', marginTop: '60px', fontSize: '14px' }}>
                  <p>Koi tool call abhi nahi hui.</p>
                  <p style={{ marginTop: '6px', fontSize: '12px' }}>
                    Mic button tap karke bolen ya text likhein: <br />
                    <code>"do kilo cheeni bik gayi"</code>
                  </p>
                </div>
              ) : (
                activities.map((act, idx) => {
                  const toolName = act.tool || act.tool_name || 'unknown_tool'
                  const isVerified = act.verified
                  const args = act.args || {}
                  const result = act.result || {}

                  return (
                    <div key={idx} className="activity-card">
                      <div className="activity-header">
                        <span className="tool-name-badge">{toolName}()</span>
                        <div>
                          {isVerified === true && (
                            <span className="verified-icon verified-true">
                              ✓ Verified True
                            </span>
                          )}
                          {isVerified === false && (
                            <span className="verified-icon verified-false">
                              ✗ Verified False
                            </span>
                          )}
                          {isVerified === null || isVerified === undefined ? (
                            <span className="verified-icon verified-read">
                              ● Read Operation
                            </span>
                          ) : null}
                        </div>
                      </div>

                      <div className="activity-meta">
                        <strong>Args:</strong>
                      </div>
                      <div className="activity-code">
                        {JSON.stringify(args, null, 2)}
                      </div>

                      <div className="activity-meta" style={{ marginTop: '8px' }}>
                        <strong>Result:</strong>
                      </div>
                      <div className="activity-code">
                        {JSON.stringify(result, null, 2)}
                      </div>
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: Multimodal Invoice Intake Flow */}
      {activeTab === 'invoice' && (
        <div>
          <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '16px', padding: '20px', marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
              <div>
                <h2 style={{ fontSize: '18px', fontWeight: 700 }}>🧾 Multimodal Kiryana Invoice Intake</h2>
                <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '4px' }}>
                  Gemini Multimodal extracts lines with strict schema (item, quantity, unit, cost, confidence, raw_text).
                  <br />
                  <strong style={{ color: '#f59e0b' }}>⚠️ Guardrail:</strong> Stock is NEVER auto-added without explicit shopkeeper confirmation.
                </p>
              </div>

              {/* Sample Test Buttons */}
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button
                  className="chip"
                  style={{ background: '#0f172a', borderColor: '#38bdf8' }}
                  onClick={() => handleTestSample('invoice_wholesale_mart.png')}
                  disabled={invoiceLoading}
                >
                  🧪 Sample 1: Wholesale Mart
                </button>
                <button
                  className="chip"
                  style={{ background: '#0f172a', borderColor: '#f59e0b' }}
                  onClick={() => handleTestSample('invoice_handwritten_parcha.png')}
                  disabled={invoiceLoading}
                >
                  🧪 Sample 2: Parcha (&lt;0.7 Flag)
                </button>
                <button
                  className="chip"
                  style={{ background: '#0f172a', borderColor: '#10b981' }}
                  onClick={() => handleTestSample('invoice_new_supplier.png')}
                  disabled={invoiceLoading}
                >
                  🧪 Sample 3: New Supplier
                </button>
              </div>
            </div>

            {/* Custom Upload Box */}
            <div
              className="invoice-upload-box"
              style={{ marginTop: '16px' }}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                style={{ display: 'none' }}
                onChange={(e) => handleFileUpload(e.target.files[0])}
              />
              <p style={{ fontSize: '16px', fontWeight: 600, color: '#e2e8f0' }}>
                📷 Click to upload any Kiryana Invoice / Parcha Image
              </p>
              <p style={{ fontSize: '12px', color: '#64748b', marginTop: '6px' }}>
                PNG, JPG, or WEBP. Gemini Multimodal parses line items & matches alias table automatically.
              </p>
            </div>
          </div>

          {invoiceLoading && (
            <div style={{ textAlign: 'center', padding: '40px', color: '#38bdf8' }}>
              <h3>⚡ Gemini Multimodal extracting invoice line items...</h3>
            </div>
          )}

          {/* Extracted Invoice Review Section */}
          {extractedInvoice && !invoiceLoading && (
            <div style={{ display: 'grid', gridTemplateColumns: '380px 1fr', gap: '20px' }}>
              {/* Left: Invoice Image Preview */}
              <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '16px', padding: '16px' }}>
                <h3 style={{ fontSize: '15px', marginBottom: '12px', color: '#cbd5e1' }}>📄 Invoice Document</h3>
                {extractedInvoice.image_url ? (
                  <img
                    src={extractedInvoice.image_url}
                    alt="Invoice"
                    style={{ width: '100%', borderRadius: '10px', border: '1px solid #475569', objectFit: 'contain' }}
                  />
                ) : (
                  <div style={{ height: '300px', background: '#0f172a', borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b' }}>
                    Image Stored in /invoices
                  </div>
                )}
                <div style={{ marginTop: '14px', fontSize: '13px', color: '#94a3b8' }}>
                  <div><strong>Supplier:</strong> {extractedInvoice.supplier_name}</div>
                  <div><strong>Invoice #:</strong> {extractedInvoice.invoice_number}</div>
                  <div><strong>Date:</strong> {extractedInvoice.invoice_date}</div>
                  <div><strong>Total:</strong> Rs. {extractedInvoice.total_amount?.toLocaleString()}</div>
                  <div style={{ marginTop: '6px' }}>
                    <span className="badge badge-warning">Status: {extractedInvoice.status}</span>
                  </div>
                </div>
              </div>

              {/* Right: Extracted Table & Confirmation */}
              <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '16px', padding: '20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <h3 style={{ fontSize: '16px', fontWeight: 700 }}>
                    Extracted Lines ({editableLines.length} Items)
                  </h3>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>
                    Review, edit quantities, and confirm below
                  </span>
                </div>

                <div style={{ overflowX: 'auto' }}>
                  <table className="invoice-table">
                    <thead>
                      <tr>
                        <th>Item Name</th>
                        <th>Catalog Match</th>
                        <th>Confidence</th>
                        <th>Qty</th>
                        <th>Unit</th>
                        <th>Cost (PKR)</th>
                        <th>Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {editableLines.map((line, idx) => (
                        <tr key={idx} className={line.low_confidence ? 'row-flagged' : ''}>
                          <td>
                            <input
                              className="table-input"
                              value={line.item_name}
                              onChange={(e) => handleLineChange(idx, 'item_name', e.target.value)}
                            />
                            <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                              Raw: {line.raw_text}
                            </div>
                          </td>
                          <td>
                            {line.match_status === 'matched' ? (
                              <span className="badge badge-success" style={{ fontSize: '11px' }}>
                                ✓ {line.matched_name}
                              </span>
                            ) : (
                              <div>
                                <span className="badge badge-warning" style={{ fontSize: '11px', marginBottom: '4px' }}>
                                  ❓ Unmatched
                                </span>
                                <div>
                                  <label style={{ fontSize: '11px', color: '#38bdf8', cursor: 'pointer' }}>
                                    <input
                                      type="checkbox"
                                      checked={line.create_new || false}
                                      onChange={() => handleToggleCreateNew(idx)}
                                      style={{ marginRight: '4px' }}
                                    />
                                    + Create New Product
                                  </label>
                                </div>
                              </div>
                            )}
                          </td>
                          <td>
                            {line.low_confidence ? (
                              <span className="badge badge-danger" style={{ fontSize: '11px' }}>
                                ⚠️ {(line.confidence * 100).toFixed(0)}% (Verify!)
                              </span>
                            ) : (
                              <span className="badge badge-success" style={{ fontSize: '11px' }}>
                                {(line.confidence * 100).toFixed(0)}%
                              </span>
                            )}
                          </td>
                          <td style={{ width: '80px' }}>
                            <input
                              type="number"
                              className="table-input"
                              value={line.quantity}
                              onChange={(e) => handleLineChange(idx, 'quantity', parseFloat(e.target.value) || 0)}
                            />
                          </td>
                          <td style={{ width: '80px' }}>
                            <select
                              className="table-input"
                              value={line.unit}
                              onChange={(e) => handleLineChange(idx, 'unit', e.target.value)}
                            >
                              <option value="kg">kg</option>
                              <option value="packet">packet</option>
                              <option value="liter">liter</option>
                              <option value="bottle">bottle</option>
                              <option value="bag">bag</option>
                            </select>
                          </td>
                          <td style={{ width: '100px' }}>
                            <input
                              type="number"
                              className="table-input"
                              value={line.unit_cost}
                              onChange={(e) => handleLineChange(idx, 'unit_cost', parseFloat(e.target.value) || 0)}
                            />
                          </td>
                          <td style={{ fontWeight: 600, color: '#10b981' }}>
                            Rs. {(line.quantity * line.unit_cost).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Confirm Action Button */}
                <div style={{ marginTop: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ fontSize: '13px', color: '#94a3b8' }}>
                    All items will be updated via <code>adjust_stock</code> with post-write verification.
                  </div>
                  <button
                    className="confirm-btn"
                    onClick={handleConfirmInvoice}
                    disabled={invoiceLoading || confirmStatus?.success}
                  >
                    ✓ Confirm & Add Stock (اسٹاک میں شامل کریں)
                  </button>
                </div>

                {/* Confirmation Feedback */}
                {confirmStatus && (
                  <div style={{ marginTop: '16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid #10b981', borderRadius: '12px', padding: '16px' }}>
                    <h4 style={{ color: '#4ade80', fontSize: '14px', marginBottom: '8px' }}>
                      {confirmStatus.message}
                    </h4>
                    <div style={{ fontSize: '13px', color: '#cbd5e1' }}>
                      {confirmStatus.applied_items?.map((item, idx) => (
                        <div key={idx} style={{ marginTop: '4px' }}>
                          • <strong>{item.item_name}</strong>: +{item.quantity_added} {item.unit} added (New Stock: {item.new_stock} {item.unit}) -{' '}
                          <span style={{ color: item.verified ? '#4ade80' : '#fb7185', fontWeight: 600 }}>
                            {item.verified ? '✓ Verified True' : '✗ Failed Verification'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Udhaar Khata (Phase 5) */}
      {activeTab === 'udhaar' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* KPI Summary Cards */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">💳 Total Outstanding Udhaar (کل بقایا)</span>
              <span className="kpi-value" style={{ color: '#fb7185' }}>
                Rs. {customers.reduce((sum, c) => sum + (c.current_balance > 0 ? c.current_balance : 0), 0).toLocaleString()}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">👥 Total Customers (کل گاہک)</span>
              <span className="kpi-value" style={{ color: '#38bdf8' }}>
                {customers.length}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">⚠️ Accounts with Balance (بقایا والے)</span>
              <span className="kpi-value" style={{ color: '#f59e0b' }}>
                {customers.filter(c => c.current_balance > 0).length}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">✅ Fully Cleared (حساب برابر)</span>
              <span className="kpi-value" style={{ color: '#4ade80' }}>
                {customers.filter(c => c.current_balance <= 0).length}
              </span>
            </div>
          </div>

          {/* Search Bar & Ambiguity Protection Notice */}
          <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '16px 20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '240px' }}>
                <span style={{ fontSize: '18px' }}>🔍</span>
                <input
                  type="text"
                  placeholder="Gahak ka naam ya phone talash karein (e.g. Ali, Ali Raza, Usman)..."
                  value={customerSearch}
                  onChange={(e) => setCustomerSearch(e.target.value)}
                  style={{
                    background: '#0f172a',
                    border: '1px solid var(--border)',
                    color: '#fff',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    fontSize: '14px',
                    width: '100%'
                  }}
                />
              </div>
              <button
                onClick={fetchCustomers}
                style={{
                  background: 'transparent',
                  border: '1px solid #475569',
                  color: '#94a3b8',
                  borderRadius: '8px',
                  padding: '8px 16px',
                  fontSize: '13px',
                  cursor: 'pointer'
                }}
              >
                🔄 Refresh Khata
              </button>
            </div>

            {/* Fuzzy Customer Matching Ambiguity Protection Notice */}
            <div style={{ background: 'rgba(56, 189, 248, 0.08)', border: '1px solid rgba(56, 189, 248, 0.25)', borderRadius: '10px', padding: '10px 14px', fontSize: '13px', color: '#cbd5e1', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <span style={{ fontSize: '16px' }}>🛡️</span>
              <span>
                <strong>Fuzzy Customer Matching:</strong> Agar do gahak ke naam qareeb hon (e.g. <code>Ali</code> vs <code>Ali Raza</code>), DukaanSaathi andaze ke bajaye shopkeeper se poochta hai taake ghalat khate mein entry na ho.
              </span>
            </div>
          </div>

          {/* Customers Grid */}
          <div className="customers-grid">
            {customers
              .filter(c =>
                !customerSearch ||
                c.name.toLowerCase().includes(customerSearch.toLowerCase()) ||
                (c.urdu_name && c.urdu_name.includes(customerSearch)) ||
                (c.phone && c.phone.includes(customerSearch))
              )
              .map((c) => {
                const hasBalance = c.current_balance > 0
                return (
                  <div key={c.id} className="customer-card">
                    <div className="customer-header">
                      <div>
                        <div className="customer-name">{c.name}</div>
                        <div className="customer-urdu-name urdu-text" style={{ textAlign: 'left', lineHeight: 1.4 }}>
                          {c.urdu_name}
                        </div>
                        <div className="customer-phone">📞 {c.phone}</div>
                      </div>
                      <span className={`badge ${hasBalance ? 'badge-danger' : 'badge-success'}`}>
                        {hasBalance ? 'Baqaya Baqi' : '✓ Cleared'}
                      </span>
                    </div>

                    <div className="customer-balance-box">
                      <span style={{ fontSize: '13px', color: '#94a3b8' }}>Baqaya (بقایا):</span>
                      <span className={`balance-amount ${!hasBalance ? 'balance-cleared' : ''}`}>
                        Rs. {c.current_balance.toLocaleString()}
                      </span>
                    </div>

                    <div className="customer-actions">
                      <button
                        className="action-btn action-btn-primary"
                        onClick={() => {
                          setSelectedCustomer(c)
                          setModalType('udhaar')
                          setAmountInput('')
                          setNoteInput('')
                        }}
                      >
                        ➕ + Udhaar
                      </button>
                      <button
                        className="action-btn action-btn-success"
                        onClick={() => {
                          setSelectedCustomer(c)
                          setModalType('payment')
                          setAmountInput('')
                          setNoteInput('')
                        }}
                      >
                        💳 Wasooli
                      </button>
                      <button
                        className="action-btn"
                        onClick={() => {
                          setSelectedCustomer(c)
                          setModalType('history')
                        }}
                      >
                        📜 Ledger
                      </button>
                      <button
                        className="action-btn action-btn-reminder"
                        onClick={() => openReminderModal(c, 'roman_urdu')}
                      >
                        💬 Reminder
                      </button>
                    </div>
                  </div>
                )
              })}
          </div>

          {/* MODAL 1: Add Udhaar */}
          {modalType === 'udhaar' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 style={{ fontSize: '16px', color: '#fb7185' }}>
                    ➕ Record Udhaar: {selectedCustomer.name} ({selectedCustomer.urdu_name})
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ marginBottom: '16px', fontSize: '13px', color: '#94a3b8' }}>
                  Current Balance: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '12px', color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                      Udhaar Amount (PKR):
                    </label>
                    <input
                      type="number"
                      placeholder="e.g. 500"
                      value={amountInput}
                      onChange={(e) => setAmountInput(e.target.value)}
                      style={{ width: '100%', background: '#0f172a', border: '1px solid var(--border)', color: '#fff', borderRadius: '8px', padding: '10px 12px', fontSize: '15px' }}
                      autoFocus
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12px', color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                      Note / Description (Optional):
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Cheeni & ghee udhaar"
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      style={{ width: '100%', background: '#0f172a', border: '1px solid var(--border)', color: '#fff', borderRadius: '8px', padding: '10px 12px', fontSize: '13px' }}
                    />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                    <button
                      className="action-btn"
                      onClick={() => setModalType(null)}
                      style={{ padding: '8px 16px' }}
                    >
                      Cancel
                    </button>
                    <button
                      className="confirm-btn"
                      onClick={handleCustomerUdhaar}
                      disabled={!amountInput || actionLoading}
                      style={{ background: '#f43f5e', padding: '8px 20px', fontSize: '14px' }}
                    >
                      {actionLoading ? 'Recording...' : '✓ Add Udhaar & Verify'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* MODAL 2: Record Payment / Wasooli */}
          {modalType === 'payment' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 style={{ fontSize: '16px', color: '#4ade80' }}>
                    💳 Record Payment: {selectedCustomer.name} ({selectedCustomer.urdu_name})
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ marginBottom: '16px', fontSize: '13px', color: '#94a3b8' }}>
                  Current Balance: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '12px', color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                      Wasooli Amount (PKR):
                    </label>
                    <input
                      type="number"
                      placeholder="e.g. 200"
                      value={amountInput}
                      onChange={(e) => setAmountInput(e.target.value)}
                      style={{ width: '100%', background: '#0f172a', border: '1px solid var(--border)', color: '#fff', borderRadius: '8px', padding: '10px 12px', fontSize: '15px' }}
                      autoFocus
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12px', color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                      Payment Note (Optional):
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Cash wasooli"
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      style={{ width: '100%', background: '#0f172a', border: '1px solid var(--border)', color: '#fff', borderRadius: '8px', padding: '10px 12px', fontSize: '13px' }}
                    />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
                    <button
                      className="action-btn"
                      onClick={() => setModalType(null)}
                      style={{ padding: '8px 16px' }}
                    >
                      Cancel
                    </button>
                    <button
                      className="confirm-btn"
                      onClick={handleCustomerPayment}
                      disabled={!amountInput || actionLoading}
                      style={{ background: '#10b981', padding: '8px 20px', fontSize: '14px' }}
                    >
                      {actionLoading ? 'Recording...' : '✓ Record Payment & Verify'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* MODAL 3: Ledger Transaction History */}
          {modalType === 'history' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 style={{ fontSize: '16px', color: '#38bdf8' }}>
                    📜 Khata Ledger History: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '14px' }}>
                  Total Current Baqaya: <strong style={{ color: selectedCustomer.current_balance > 0 ? '#fb7185' : '#4ade80' }}>
                    Rs. {selectedCustomer.current_balance.toLocaleString()}
                  </strong>
                </div>
                <div className="tx-timeline">
                  {(!selectedCustomer.history || selectedCustomer.history.length === 0) ? (
                    <div style={{ padding: '20px', textAlign: 'center', color: '#64748b' }}>
                      Koi pichli entry maujood nahi hai.
                    </div>
                  ) : (
                    selectedCustomer.history.map((tx, idx) => {
                      const isUdhaar = tx.type === 'udhaar'
                      return (
                        <div key={idx} className="tx-item">
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <span style={{
                                padding: '2px 8px',
                                borderRadius: '4px',
                                fontSize: '11px',
                                fontWeight: 700,
                                background: isUdhaar ? 'rgba(244, 63, 94, 0.2)' : 'rgba(34, 197, 94, 0.2)',
                                color: isUdhaar ? '#fb7185' : '#4ade80'
                              }}>
                                {isUdhaar ? '+ UDHAAR' : '- WASOOLI'}
                              </span>
                              <strong style={{ fontSize: '14px', color: '#f8fafc' }}>
                                Rs. {tx.amount.toLocaleString()}
                              </strong>
                              <span style={{ color: '#4ade80', fontSize: '12px' }}>✓ Verified</span>
                            </div>
                            <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                              {tx.note || 'No note'} • {new Date(tx.timestamp).toLocaleString()}
                            </div>
                          </div>
                          <div style={{ textAlign: 'right', fontSize: '12px', color: '#64748b' }}>
                            <div>Balance:</div>
                            <div style={{ fontWeight: 600, color: '#cbd5e1' }}>Rs. {tx.new_balance.toLocaleString()}</div>
                          </div>
                        </div>
                      )
                    })
                  )}
                </div>
              </div>
            </div>
          )}

          {/* MODAL 4: Draft Reminder Message */}
          {modalType === 'reminder' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 style={{ fontSize: '16px', color: '#38bdf8' }}>
                    💬 Draft Reminder Message: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>

                {/* Language Switcher Tabs */}
                <div style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}>
                  <button
                    className={`tab-btn ${reminderLang === 'roman_urdu' ? 'active' : ''}`}
                    style={{ padding: '6px 14px', fontSize: '12px' }}
                    onClick={() => switchReminderLang('roman_urdu')}
                  >
                    Roman Urdu
                  </button>
                  <button
                    className={`tab-btn ${reminderLang === 'urdu' ? 'active' : ''}`}
                    style={{ padding: '6px 14px', fontSize: '12px' }}
                    onClick={() => switchReminderLang('urdu')}
                  >
                    اردو (Urdu Script)
                  </button>
                </div>

                {/* Reminder Box */}
                {actionLoading ? (
                  <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>
                    DukaanSaathi reminder draft kar raha hai...
                  </div>
                ) : (
                  <div>
                    <div
                      className={`reminder-box ${reminderLang === 'urdu' ? 'urdu-text' : ''}`}
                      dir={reminderLang === 'urdu' ? 'rtl' : 'ltr'}
                    >
                      {reminderDraft?.reminder_text}
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '16px', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                        Baqaya: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                      </div>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button
                          className="action-btn"
                          onClick={copyReminderToClipboard}
                          style={{ background: copiedReminder ? '#059669' : '#334155', color: '#fff', padding: '8px 16px' }}
                        >
                          {copiedReminder ? '✓ Copied to Clipboard!' : '📋 Copy Reminder'}
                        </button>
                        {selectedCustomer.phone && (
                          <a
                            href={`https://wa.me/${selectedCustomer.phone.replace(/[^0-9]/g, '')}?text=${encodeURIComponent(reminderDraft?.reminder_text || '')}`}
                            target="_blank"
                            rel="noreferrer"
                            className="action-btn action-btn-success"
                            style={{ textDecoration: 'none', padding: '8px 16px' }}
                          >
                            💬 WhatsApp
                          </a>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: Purchase Orders (Phase 6) */}
      {activeTab === 'purchase-orders' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Stock Forecast KPIs */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">📦 Total Items</span>
              <span className="kpi-value" style={{ color: '#38bdf8' }}>
                {stockForecast?.total_items || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">⚠️ Items Needing Reorder</span>
              <span className="kpi-value" style={{ color: '#f59e0b' }}>
                {stockForecast?.reorder_needed_count || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">🔴 Critical Items</span>
              <span className="kpi-value" style={{ color: '#fb7185' }}>
                {stockForecast?.reorder_items?.filter(r => r.urgency === 'critical').length || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">📋 Total POs</span>
              <span className="kpi-value" style={{ color: '#a78bfa' }}>
                {purchaseOrders.length}
              </span>
            </div>
          </div>

          {/* Stock Forecast Table */}
          <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexWrap: 'wrap', gap: '10px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 700 }}>📊 Stock Forecast — Days of Stock Left</h3>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={fetchStockForecast}
                  style={{ background: 'transparent', border: '1px solid #475569', color: '#94a3b8', borderRadius: '8px', padding: '6px 14px', fontSize: '12px', cursor: 'pointer' }}
                >
                  🔄 Refresh Forecast
                </button>
                <button
                  className="confirm-btn"
                  onClick={handleDraftPO}
                  disabled={poLoading}
                  style={{ padding: '8px 18px', fontSize: '13px' }}
                >
                  {poLoading ? 'Drafting...' : '📦 Draft Purchase Order'}
                </button>
              </div>
            </div>

            <div style={{ overflowX: 'auto' }}>
              <table className="invoice-table forecast-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Stock</th>
                    <th>Daily Sales</th>
                    <th>Days Left</th>
                    <th>Reorder Level</th>
                    <th>Supplier</th>
                    <th>Urgency</th>
                  </tr>
                </thead>
                <tbody>
                  {(stockForecast?.all_forecasts || []).map((fc, idx) => (
                    <tr key={idx} className={fc.needs_reorder ? 'row-flagged' : ''}>
                      <td>
                        <strong>{fc.name}</strong>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>{fc.urdu_name}</div>
                      </td>
                      <td>{fc.current_stock} {fc.unit}</td>
                      <td>{fc.daily_sales_rate} {fc.unit}/day</td>
                      <td style={{ fontWeight: 700, color: fc.urgency === 'critical' ? '#fb7185' : fc.urgency === 'warning' ? '#fbbf24' : '#4ade80' }}>
                        {fc.days_left} din
                      </td>
                      <td>{fc.reorder_level} {fc.unit}</td>
                      <td style={{ fontSize: '12px', color: '#94a3b8' }}>{fc.supplier_name}</td>
                      <td>
                        <span className={`urgency-badge urgency-${fc.urgency}`}>
                          {fc.urgency === 'critical' ? '🔴' : fc.urgency === 'warning' ? '🟡' : '🟢'} {fc.urgency}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Purchase Orders List */}
          <div style={{ background: 'var(--card-bg)', border: '1px solid var(--border)', borderRadius: '16px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 700 }}>📋 Purchase Orders</h3>
              <button
                onClick={fetchPurchaseOrders}
                style={{ background: 'transparent', border: '1px solid #475569', color: '#94a3b8', borderRadius: '8px', padding: '6px 14px', fontSize: '12px', cursor: 'pointer' }}
              >
                🔄 Refresh POs
              </button>
            </div>

            {purchaseOrders.length === 0 ? (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '40px' }}>
                <p>Koi Purchase Order abhi nahi hai.</p>
                <p style={{ fontSize: '12px', marginTop: '6px' }}>Pehle stock check karein, phir "Draft Purchase Order" button dabayein.</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {purchaseOrders.map((po) => {
                  const statusColor = po.status === 'approved' ? '#4ade80' : po.status === 'rejected' ? '#fb7185' : '#fbbf24'
                  const statusBg = po.status === 'approved' ? 'rgba(34,197,94,0.15)' : po.status === 'rejected' ? 'rgba(244,63,94,0.15)' : 'rgba(245,158,11,0.15)'
                  return (
                    <div key={po.po_id || po.id} className="po-card">
                      {/* PO Header */}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
                        <div>
                          <div style={{ fontSize: '15px', fontWeight: 700, color: '#f8fafc' }}>
                            📦 {po.po_id || po.id}
                          </div>
                          <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '2px' }}>
                            Supplier: <strong style={{ color: '#cbd5e1' }}>{po.supplier_name}</strong>
                          </div>
                          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>
                            {new Date(po.created_at).toLocaleString()}
                          </div>
                        </div>
                        <span style={{ padding: '4px 12px', borderRadius: '9999px', fontSize: '12px', fontWeight: 700, background: statusBg, color: statusColor, border: `1px solid ${statusColor}40` }}>
                          {po.status === 'pending_approval' ? '⏳ Pending Approval' : po.status === 'approved' ? '✅ Approved' : '❌ Rejected'}
                        </span>
                      </div>

                      {/* PO Items Table */}
                      <div style={{ overflowX: 'auto', marginBottom: '12px' }}>
                        <table className="invoice-table" style={{ marginTop: '0' }}>
                          <thead>
                            <tr>
                              <th>Item</th>
                              <th>Current Stock</th>
                              <th>Days Left</th>
                              <th>Suggested Qty</th>
                              <th>Unit Cost</th>
                              <th>Line Total</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(po.items || []).map((item, idx) => (
                              <tr key={idx}>
                                <td>
                                  <strong>{item.item_name}</strong>
                                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>{item.urdu_name}</div>
                                </td>
                                <td>{item.current_stock} {item.unit}</td>
                                <td style={{ color: item.days_left <= 1 ? '#fb7185' : '#fbbf24', fontWeight: 600 }}>
                                  {item.days_left} din
                                </td>
                                <td style={{ fontWeight: 700, color: '#38bdf8' }}>{item.suggested_quantity} {item.unit}</td>
                                <td>Rs. {item.unit_cost?.toLocaleString()}</td>
                                <td style={{ fontWeight: 600, color: '#10b981' }}>Rs. {item.line_total?.toLocaleString()}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      {/* One-sentence explanation */}
                      <div style={{ background: 'rgba(56, 189, 248, 0.08)', border: '1px solid rgba(56, 189, 248, 0.25)', borderRadius: '10px', padding: '10px 14px', fontSize: '13px', color: '#cbd5e1', marginBottom: '12px' }}>
                        💡 {po.one_sentence_explanation}
                      </div>

                      {/* Total & Actions */}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                        <div style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc' }}>
                          Total: Rs. {po.total_estimated_cost?.toLocaleString()}
                        </div>
                        {po.status === 'pending_approval' && (
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <button
                              className="action-btn action-btn-success"
                              style={{ padding: '8px 20px', fontWeight: 700 }}
                              onClick={() => handleApprovePO(po.po_id || po.id)}
                              disabled={poLoading}
                            >
                              ✅ Approve
                            </button>
                            <button
                              className="action-btn"
                              style={{ padding: '8px 20px', fontWeight: 700, background: 'rgba(244,63,94,0.15)', color: '#fb7185', borderColor: 'rgba(244,63,94,0.4)' }}
                              onClick={() => handleRejectPO(po.po_id || po.id)}
                              disabled={poLoading}
                            >
                              ❌ Reject
                            </button>
                          </div>
                        )}
                        {po.status === 'approved' && po.approved_by && (
                          <div style={{ fontSize: '12px', color: '#4ade80' }}>
                            Approved by: {po.approved_by} • {po.approved_at ? new Date(po.approved_at).toLocaleString() : ''}
                          </div>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          {/* Guardrail Notice */}
          <div style={{ background: 'rgba(245, 158, 11, 0.08)', border: '1px solid rgba(245, 158, 11, 0.3)', borderRadius: '12px', padding: '12px 16px', fontSize: '13px', color: '#fbbf24', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '18px' }}>🛡️</span>
            <span>
              <strong>Guardrail:</strong> Purchase Orders can only be approved or rejected from this UI screen. The AI agent can draft POs but can NEVER approve them autonomously.
            </span>
          </div>
        </div>
      )}

      {/* Live Inventory Bar */}
      <div className="stock-bar">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 style={{ fontSize: '15px', color: '#cbd5e1' }}>📦 Live Kiryana Stock Overview</h3>
          <button
            onClick={fetchItems}
            style={{ background: 'transparent', border: '1px solid #475569', color: '#94a3b8', borderRadius: '6px', padding: '4px 10px', fontSize: '12px', cursor: 'pointer' }}
          >
            Refresh
          </button>
        </div>
        <div className="stock-grid">
          {items.map((item, i) => (
            <div key={i} className="stock-item-pill">
              <div className="stock-item-name">{item.name} ({item.urdu_name})</div>
              <div className="stock-item-qty">{item.stock_quantity} {item.unit}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
