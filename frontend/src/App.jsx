import React, { useState, useEffect, useRef } from 'react'

const UI_STRINGS = {
  roman_urdu: {
    tagline: "Aapki dukaan ka rozana hisaab, udhaar aur stock register",
    dashboard: "📊 Dashboard",
    chat: "💬 Voice & Chat",
    invoice: "🧾 Bill / Parcha",
    udhaar: "📒 Udhaar Khata",
    po: "📦 Maal Mangwayein",
    todaySales: "Aaj Ki Bikri",
    estimatedProfit: "Takhmeena Munafa",
    lowStockItems: "Kam Stock Items",
    totalUdhaar: "Kul Baqaya Udhaar",
    dailySummary: "Aaj Ka Khulasa (خلاصہ)",
    topSellers: "Zyada Bikne Wali Cheezein",
    lockShop: "🔒 Lock Shop",
    refresh: "Taaza Karein",
    item: "Cheez",
    soldQty: "Bikri",
    revenue: "Kul Raqam",
    profit: "Munafa"
  },
  urdu: {
    tagline: "آپ کی دکان کا روزانہ حساب، ادھار اور اسٹاک رجسٹر",
    dashboard: "📊 ڈیش بورڈ",
    chat: "💬 وائس اور چیٹ",
    invoice: "🧾 بل / پرچہ",
    udhaar: "📒 ادھار کھاتہ",
    po: "📦 مال منگوائیں",
    todaySales: "آج کی کل فروخت",
    estimatedProfit: "تخمینہ منافع",
    lowStockItems: "کم اسٹاک اشیاء",
    totalUdhaar: "کل بقایا ادھار",
    dailySummary: "آج کا روزانہ خلاصہ",
    topSellers: "زیادہ فروخت ہونے والی اشیاء",
    lockShop: "🔒 دکان لاک کریں",
    refresh: "تازہ کریں",
    item: "چیز",
    soldQty: "فروخت مقدار",
    revenue: "کل رقم",
    profit: "منافع"
  },
  english: {
    tagline: "Daily sales, customer credit ledger, and stock notebook for your shop",
    dashboard: "📊 Dashboard",
    chat: "💬 Voice & Chat",
    invoice: "🧾 Bill Scanner",
    udhaar: "📒 Udhaar Khata",
    po: "📦 Purchase Orders",
    todaySales: "Today's Sales",
    estimatedProfit: "Estimated Profit",
    lowStockItems: "Low Stock Items",
    totalUdhaar: "Total Outstanding",
    dailySummary: "Daily Shop Summary",
    topSellers: "Top Selling Items",
    lockShop: "🔒 Lock Shop",
    refresh: "Refresh",
    item: "Item",
    soldQty: "Sold Qty",
    revenue: "Revenue",
    profit: "Profit"
  }
}

const TOKEN_STORAGE_KEY = 'dukaansaathi_token'

export default function App() {
  // Authentication States
  const [authToken, setAuthToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY) || '')
  const [authUser, setAuthUser] = useState(null)
  const [authChecking, setAuthChecking] = useState(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)))
  const [authMode, setAuthMode] = useState('login') // 'login' | 'signup'
  const [authEmail, setAuthEmail] = useState('')
  const [authPassword, setAuthPassword] = useState('')
  const [authFullName, setAuthFullName] = useState('')
  const [authShopName, setAuthShopName] = useState('')
  const [authError, setAuthError] = useState('')
  const [authSubmitting, setAuthSubmitting] = useState(false)

  // App States
  const [activeTab, setActiveTab] = useState('dashboard')
  const [health, setHealth] = useState({ status: 'Connecting...', firestore: 'pending', storage: 'sqlite' })
  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: 'Salam! Main DukaanSaathi hoon. Stock check karna ho, sale likhni ho, ya customer ka udhaar dekhna ho — bol kar ya likh kar batayein.'
    }
  ])
  const [inputVal, setInputVal] = useState('')
  const [loading, setLoading] = useState(false)
  const [items, setItems] = useState([])
  const [sales, setSales] = useState([])
  const chatEndRef = useRef(null)

  // Item CRUD Modal States
  const [itemModalOpen, setItemModalOpen] = useState(false)
  const [editingItem, setEditingItem] = useState(null)
  const [itemForm, setItemForm] = useState({
    name: '',
    urdu_name: '',
    stock_quantity: '',
    unit: 'kg',
    cost_price: '',
    selling_price: '',
    low_stock_threshold: '5',
    supplier_name: 'Al-Madina Wholesale Mart',
    category: 'General Kiryana'
  })
  const [itemSaving, setItemSaving] = useState(false)

  // Sale CRUD Modal States
  const [saleModalOpen, setSaleModalOpen] = useState(false)
  const [editingSale, setEditingSale] = useState(null)
  const [saleForm, setSaleForm] = useState({
    item_id: '',
    quantity: '1',
    rate: '',
    total_amount: '',
    note: ''
  })
  const [saleSaving, setSaleSaving] = useState(false)

  // Customer Create/Edit Modal States
  const [customerFormModal, setCustomerFormModal] = useState(false)
  const [editingCustomerRecord, setEditingCustomerRecord] = useState(null)
  const [customerForm, setCustomerForm] = useState({
    name: '',
    urdu_name: '',
    phone: '',
    current_balance: '0'
  })

  // Voice & Audio Recording States
  const [isRecording, setIsRecording] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [micError, setMicError] = useState(null)
  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const recordingTimerRef = useRef(null)

  // Invoice Intake States
  const [invoiceLoading, setInvoiceLoading] = useState(false)
  const [extractedInvoice, setExtractedInvoice] = useState(null)
  const [editableLines, setEditableLines] = useState([])
  const [confirmStatus, setConfirmStatus] = useState(null)
  const [invoiceError, setInvoiceError] = useState(null)
  const fileInputRef = useRef(null)

  // Udhaar & Customer Khata States
  const [customers, setCustomers] = useState([])
  const [selectedCustomer, setSelectedCustomer] = useState(null)
  const [modalType, setModalType] = useState(null)
  const [amountInput, setAmountInput] = useState('')
  const [noteInput, setNoteInput] = useState('')
  const [customerSearch, setCustomerSearch] = useState('')
  const [actionLoading, setActionLoading] = useState(false)
  const [copiedReminder, setCopiedReminder] = useState(false)
  const [reminderLang, setReminderLang] = useState('roman_urdu')
  const [reminderDraft, setReminderDraft] = useState(null)

  // Purchase Orders & Stock Forecast States
  const [purchaseOrders, setPurchaseOrders] = useState([])
  const [stockForecast, setStockForecast] = useState(null)
  const [poLoading, setPoLoading] = useState(false)

  // Dashboard, PIN & Language States
  const [currentLanguage, setCurrentLanguage] = useState('roman_urdu')
  const [isLocked, setIsLocked] = useState(false)
  const [pinModalOpen, setPinModalOpen] = useState(false)
  const [pinInput, setPinInput] = useState('')
  const [pinError, setPinError] = useState('')
  const [dashboardData, setDashboardData] = useState(null)
  const [dashboardLoading, setDashboardLoading] = useState(false)
  const [dashboardError, setDashboardError] = useState(null)

  const quickPrompts = [
    "2 kilo cheeni bik gayi",
    "Atta kitna bacha hai?",
    "Kam stock kis cheez ka hai?",
    "Ali ka kitna baqaya hai?"
  ]

  const isUrduText = (text) => /[\u0600-\u06FF]/.test(text || '')

  const apiFetch = (url, options = {}, tokenOverride = null) => {
    const activeToken = tokenOverride ?? authToken
    const headers = new Headers(options.headers || {})
    if (activeToken) {
      headers.set('Authorization', `Bearer ${activeToken}`)
    }
    return fetch(url, { ...options, headers })
  }

  const handleSignOut = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    setAuthToken('')
    setAuthUser(null)
    setItems([])
    setSales([])
    setCustomers([])
    setPurchaseOrders([])
    setStockForecast(null)
    setDashboardData(null)
    setExtractedInvoice(null)
    setActiveTab('dashboard')
  }

  const loadAllStoreData = (tokenOverride = null) => {
    fetchDashboard(tokenOverride)
    fetchItems(tokenOverride)
    fetchSales(tokenOverride)
    fetchCustomers(tokenOverride)
    fetchStockForecast(tokenOverride)
    fetchPurchaseOrders(tokenOverride)
  }

  const fetchItems = (tokenOverride = null) => {
    apiFetch('/api/items', {}, tokenOverride)
      .then(res => res.json())
      .then(data => {
        if (data.items) setItems(data.items)
      })
      .catch(() => {})
  }

  const fetchSales = (tokenOverride = null) => {
    apiFetch('/api/sales?limit=50', {}, tokenOverride)
      .then(res => res.json())
      .then(data => {
        if (data.sales) setSales(data.sales)
      })
      .catch(() => {})
  }

  const fetchCustomers = (tokenOverride = null) => {
    apiFetch('/api/customers', {}, tokenOverride)
      .then(res => res.json())
      .then(data => {
        if (data.customers) setCustomers(data.customers)
      })
      .catch(() => {})
  }

  const fetchStockForecast = (tokenOverride = null) => {
    apiFetch('/api/stock-forecast', {}, tokenOverride)
      .then(res => res.json())
      .then(data => {
        if (data.success) setStockForecast(data)
      })
      .catch(() => {})
  }

  const fetchPurchaseOrders = (tokenOverride = null) => {
    apiFetch('/api/purchase-orders', {}, tokenOverride)
      .then(res => res.json())
      .then(data => {
        if (data.purchase_orders) setPurchaseOrders(data.purchase_orders)
      })
      .catch(() => {})
  }

  const handleSeedDemo = async () => {
    setDashboardLoading(true);
    try {
      const res = await apiFetch("/api/seed-demo", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        await fetchDashboard();
        alert("Demo data successfully generated!");
      } else {
        alert(data.message || "Error generating demo data");
      }
    } catch (e) {
      alert("Error: " + e.message);
    }
    setDashboardLoading(false);
  }

  const fetchDashboard = (tokenOverride = null) => {
    setDashboardLoading(true)
    setDashboardError(null)
    apiFetch('/api/dashboard', {}, tokenOverride)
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

  useEffect(() => {
    fetch('/health')
      .then(res => res.json())
      .then(data => setHealth(data))
      .catch(() => setHealth({ status: 'Offline', firestore: 'disconnected', storage: 'sqlite' }))

    if (authToken) {
      setAuthChecking(true)
      apiFetch('/api/auth/me', {}, authToken)
        .then(res => {
          if (!res.ok) throw new Error('Session expired')
          return res.json()
        })
        .then(data => {
          setAuthUser(data.user)
          loadAllStoreData(authToken)
        })
        .catch(() => {
          handleSignOut()
        })
        .finally(() => {
          setAuthChecking(false)
        })
    }
  }, [])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleAuthSubmit = async (e, overrideCreds = null) => {
    if (e) e.preventDefault()
    setAuthError('')
    setAuthSubmitting(true)
    try {
      const mode = overrideCreds ? 'login' : authMode
      const endpoint = mode === 'signup' ? '/api/auth/signup' : '/api/auth/login'
      const body = mode === 'signup'
        ? {
            email: authEmail,
            password: authPassword,
            full_name: authFullName,
            shop_name: authShopName
          }
        : {
            email: overrideCreds ? overrideCreds.email : authEmail,
            password: overrideCreds ? overrideCreds.password : authPassword
          }

      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Authentication fail ho gayi.')
      }
      localStorage.setItem(TOKEN_STORAGE_KEY, data.token)
      setAuthToken(data.token)
      setAuthUser(data.user)
      setAuthPassword('')
      loadAllStoreData(data.token)
    } catch (err) {
      setAuthError(err.message)
    } finally {
      setAuthSubmitting(false)
    }
  }

  // Store Item CRUD Handlers
  const openAddItemModal = () => {
    setEditingItem(null)
    setItemForm({
      name: '',
      urdu_name: '',
      stock_quantity: '0',
      unit: 'kg',
      cost_price: '0',
      selling_price: '0',
      low_stock_threshold: '5',
      supplier_name: 'Al-Madina Wholesale Mart',
      category: 'General Kiryana'
    })
    setItemModalOpen(true)
  }

  const openEditItemModal = (item) => {
    setEditingItem(item)
    setItemForm({
      name: item.name || '',
      urdu_name: item.urdu_name || '',
      stock_quantity: String(item.stock_quantity ?? 0),
      unit: item.unit || 'kg',
      cost_price: String(item.cost_price ?? 0),
      selling_price: String(item.selling_price ?? 0),
      low_stock_threshold: String(item.low_stock_threshold ?? 5),
      supplier_name: item.supplier_name || 'Al-Madina Wholesale Mart',
      category: item.category || 'General Kiryana'
    })
    setItemModalOpen(true)
  }

  const handleSaveItem = async (e) => {
    e.preventDefault()
    if (!itemForm.name.trim() || itemSaving) return
    setItemSaving(true)
    try {
      const payload = {
        name: itemForm.name.trim(),
        urdu_name: itemForm.urdu_name.trim() || itemForm.name.trim(),
        stock_quantity: parseFloat(itemForm.stock_quantity) || 0,
        unit: itemForm.unit,
        cost_price: parseFloat(itemForm.cost_price) || 0,
        selling_price: parseFloat(itemForm.selling_price) || 0,
        low_stock_threshold: parseFloat(itemForm.low_stock_threshold) || 5,
        supplier_name: itemForm.supplier_name.trim() || 'Al-Madina Wholesale Mart',
        category: itemForm.category.trim() || 'General Kiryana'
      }
      const url = editingItem ? `/api/items/${editingItem.id}` : '/api/items'
      const method = editingItem ? 'PUT' : 'POST'
      const res = await apiFetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Item save nahi ho saka.')
      setItemModalOpen(false)
      fetchItems()
      fetchStockForecast()
      fetchDashboard()
    } catch (err) {
      alert(err.message)
    } finally {
      setItemSaving(false)
    }
  }

  const handleDeleteItem = async (itemId, itemName) => {
    if (!window.confirm(`Kya aap "${itemName}" ko store se hatana chahte hain?`)) return
    try {
      const res = await apiFetch(`/api/items/${itemId}`, { method: 'DELETE' })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.detail || 'Delete nahi ho saka.')
      }
      fetchItems()
      fetchStockForecast()
      fetchDashboard()
    } catch (err) {
      alert(err.message)
    }
  }

  // Sales CRUD Handlers
  const openAddSaleModal = () => {
    const firstItem = items[0]
    setEditingSale(null)
    setSaleForm({
      item_id: firstItem?.id || '',
      quantity: '1',
      rate: firstItem ? String(firstItem.selling_price || 0) : '',
      total_amount: firstItem ? String(firstItem.selling_price || 0) : '',
      note: ''
    })
    setSaleModalOpen(true)
  }

  const openEditSaleModal = (sale) => {
    setEditingSale(sale)
    setSaleForm({
      item_id: sale.item_id,
      quantity: String(sale.quantity ?? 1),
      rate: String(sale.rate ?? 0),
      total_amount: String(sale.total_amount ?? 0),
      note: sale.note || ''
    })
    setSaleModalOpen(true)
  }

  const handleSaveSale = async (e) => {
    e.preventDefault()
    if (saleSaving) return
    setSaleSaving(true)
    try {
      const qty = parseFloat(saleForm.quantity) || 0
      const rate = parseFloat(saleForm.rate) || 0
      const total = saleForm.total_amount !== '' ? parseFloat(saleForm.total_amount) : qty * rate

      if (editingSale) {
        const res = await apiFetch(`/api/sales/${editingSale.sale_id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            quantity: qty,
            rate,
            total_amount: total,
            note: saleForm.note
          })
        })
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Sale update nahi ho saki.')
      } else {
        const res = await apiFetch('/api/sales', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            item_id: saleForm.item_id,
            quantity: qty,
            rate,
            note: saleForm.note
          })
        })
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Sale record nahi ho saki.')
      }
      setSaleModalOpen(false)
      fetchSales()
      fetchItems()
      fetchDashboard()
      fetchStockForecast()
    } catch (err) {
      alert(err.message)
    } finally {
      setSaleSaving(false)
    }
  }

  const handleDeleteSale = async (saleId) => {
    if (!window.confirm('Kya aap is bikri ki entry ko hatana chahte hain? Stock wapas jor diya jayega.')) return
    try {
      const res = await apiFetch(`/api/sales/${saleId}`, { method: 'DELETE' })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.detail || 'Sale delete nahi ho saki.')
      }
      fetchSales()
      fetchItems()
      fetchDashboard()
      fetchStockForecast()
    } catch (err) {
      alert(err.message)
    }
  }

  // Customer Create / Edit Handlers
  const openAddCustomerModal = () => {
    setEditingCustomerRecord(null)
    setCustomerForm({ name: '', urdu_name: '', phone: '', current_balance: '0' })
    setCustomerFormModal(true)
  }

  const openEditCustomerModal = (cust) => {
    setEditingCustomerRecord(cust)
    setCustomerForm({
      name: cust.name || '',
      urdu_name: cust.urdu_name || '',
      phone: cust.phone || '',
      current_balance: String(cust.current_balance ?? 0)
    })
    setCustomerFormModal(true)
  }

  const handleSaveCustomerForm = async (e) => {
    e.preventDefault()
    if (!customerForm.name.trim() || actionLoading) return
    setActionLoading(true)
    try {
      if (editingCustomerRecord) {
        const res = await apiFetch(`/api/customers/${editingCustomerRecord.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: customerForm.name.trim(),
            urdu_name: customerForm.urdu_name.trim() || customerForm.name.trim(),
            phone: customerForm.phone.trim()
          })
        })
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Customer update nahi ho saka.')
      } else {
        const res = await apiFetch('/api/customers', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: customerForm.name.trim(),
            urdu_name: customerForm.urdu_name.trim() || customerForm.name.trim(),
            phone: customerForm.phone.trim(),
            current_balance: parseFloat(customerForm.current_balance) || 0
          })
        })
        const data = await res.json()
        if (!res.ok) throw new Error(data.detail || 'Customer add nahi ho saka.')
      }
      setCustomerFormModal(false)
      fetchCustomers()
      fetchDashboard()
    } catch (err) {
      alert(err.message)
    } finally {
      setActionLoading(false)
    }
  }

  const handleDeleteCustomer = async (cust) => {
    if (!window.confirm(`Kya aap "${cust.name}" ka khata delete karna chahte hain?`)) return
    try {
      const res = await apiFetch(`/api/customers/${cust.id}`, { method: 'DELETE' })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.detail || 'Delete nahi ho saka.')
      }
      setCustomerFormModal(false)
      fetchCustomers()
      fetchDashboard()
    } catch (err) {
      alert(err.message)
    }
  }

  const handleVerifyPin = async (e) => {
    if (e) e.preventDefault()
    try {
      const res = await apiFetch('/api/verify-pin', {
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
        setPinError(data.message || 'Ghalat PIN. Dobara koshish karein.')
      }
    } catch (err) {
      setPinError('Connection error: ' + err.message)
    }
  }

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

  const toggleRecording = async () => {
    setMicError(null)

    if (isRecording) {
      stopRecording()
      return
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setMicError('Microphone is browser par supported nahi hai.')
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
        stream.getTracks().forEach(track => track.stop())
        const mime = recorder.mimeType || chosenMime || 'audio/webm'
        const audioBlob = new Blob(audioChunksRef.current, { type: mime })

        if (audioBlob.size < 1024) {
          setMicError('Awaaz bohat mukhtasir thi. Dobara bolein.')
          return
        }

        await sendAudioForTranscription(audioBlob, mime)
      }

      recorder.start(250)
      setIsRecording(true)

      recordingTimerRef.current = setTimeout(() => {
        if (recorder.state === 'recording') {
          stopRecording()
        }
      }, 30000)
    } catch (err) {
      setIsRecording(false)
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setMicError('Microphone ki ijazat nahi mili. Browser settings mein allow karein.')
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        setMicError('Koi microphone nahi mila. Device check karein.')
      } else {
        setMicError(`Audio error: ${err.message}`)
      }
    }
  }

  const sendAudioForTranscription = async (audioBlob, mimeType) => {
    setTranscribing(true)
    const formData = new FormData()
    const ext = (mimeType && mimeType.includes('mp4')) ? 'mp4' : 'webm'
    formData.append('file', audioBlob, `voice_input.${ext}`)

    const backendUrl = import.meta.env.VITE_API_URL || ''
    const endpoint = `${backendUrl}/api/transcribe`

    try {
      const res = await apiFetch(endpoint, {
        method: 'POST',
        body: formData
      })
      const data = await res.json()
      if (res.ok && data.transcript) {
        setInputVal(data.transcript)
      } else if (data.error) {
        setMicError(data.message || 'Audio samajh nahi aaya. Dobara bolein.')
      }
    } catch (err) {
      setMicError('Audio upload mein masla: ' + err.message)
    } finally {
      setTranscribing(false)
    }
  }

  const handleSend = async (messageToSend) => {
    const text = (messageToSend || inputVal).trim()
    if (!text || loading) return

    setInputVal('')
    setMessages(prev => [...prev, { sender: 'user', text }])
    setLoading(true)

    try {
      const res = await apiFetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
      })
      const data = await res.json()

      setMessages(prev => [...prev, { sender: 'assistant', text: data.reply }])

      // Intercept confirmation tools
      if (data.activities && data.activities.length > 0) {
        data.activities.forEach(act => {
          if (act.tool === 'propose_add_item') {
            openAddItemModal();
            setItemForm(prev => ({
              ...prev,
              name: act.args.name || '',
              selling_price: act.args.selling_price || '0',
              cost_price: act.args.cost_price || '0',
              stock_quantity: act.args.stock_quantity || '0',
              unit: act.args.unit || 'kg'
            }));
          } else if (act.tool === 'propose_remove_item') {
            if (act.args.item_id) {
               // We need the item name to confirm
               handleDeleteItem(act.args.item_id, act.args.item_name || act.args.item_id);
            } else if (act.result && act.result.item_id) {
               handleDeleteItem(act.result.item_id, act.result.item_name || act.result.item_id);
            }
          }
        });
      }

      fetchDashboard()
      fetchItems()
      fetchSales()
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

  // Invoice Handlers
  const handleFileUpload = async (file) => {
    if (!file) return
    setInvoiceLoading(true)
    setConfirmStatus(null)
    setInvoiceError(null)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const res = await apiFetch('/api/invoices/upload', {
        method: 'POST',
        body: formData
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Invoice upload nahi ho saki.')
      setExtractedInvoice(data)
      setEditableLines(data.line_items || [])
    } catch (err) {
      setInvoiceError('Invoice parhne mein masla: ' + err.message)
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
    setInvoiceError(null)
    try {
      const res = await apiFetch('/api/invoices/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          invoice_id: extractedInvoice.invoice_id,
          confirmed_lines: editableLines
        })
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Stock update nahi ho saka.')
      setConfirmStatus(data)
      fetchDashboard()
      fetchItems()
      fetchStockForecast()
    } catch (err) {
      setInvoiceError('Confirmation mein masla: ' + err.message)
    } finally {
      setInvoiceLoading(false)
    }
  }

  // Purchase Order Handlers
  const handleDraftPO = async () => {
    setPoLoading(true)
    try {
      const res = await apiFetch('/api/purchase-orders/draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      })
      const data = await res.json()
      if (data.success) {
        fetchPurchaseOrders()
        fetchStockForecast()
      }
    } catch (err) {
      alert('Purchase order tayyar nahi ho saka: ' + err.message)
    } finally {
      setPoLoading(false)
    }
  }

  const handleApprovePO = async (poId) => {
    setPoLoading(true)
    try {
      const res = await apiFetch(`/api/purchase-orders/${poId}/approve`, {
        method: 'POST'
      })
      const data = await res.json()
      if (res.ok) {
        fetchPurchaseOrders()
        fetchDashboard()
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
      const res = await apiFetch(`/api/purchase-orders/${poId}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Shopkeeper ne reject kiya' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchPurchaseOrders()
        fetchDashboard()
      } else {
        alert(data.detail || 'Error rejecting PO')
      }
    } catch (err) {
      alert('Error: ' + err.message)
    } finally {
      setPoLoading(false)
    }
  }

  // Customer Khata Handlers
  const handleCustomerUdhaar = async () => {
    if (!selectedCustomer || !amountInput || actionLoading) return
    setActionLoading(true)
    try {
      const res = await apiFetch(`/api/customers/${selectedCustomer.id}/udhaar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ amount: parseFloat(amountInput), note: noteInput || 'Dukaan udhaar' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchCustomers()
        fetchDashboard()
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
      const res = await apiFetch(`/api/customers/${selectedCustomer.id}/payment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ amount: parseFloat(amountInput), note: noteInput || 'Baqaya wasool' })
      })
      const data = await res.json()
      if (res.ok) {
        fetchCustomers()
        fetchDashboard()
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
      const res = await apiFetch(`/api/customers/${cust.id}/reminder`, {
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
      const res = await apiFetch(`/api/customers/${selectedCustomer.id}/reminder`, {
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
  const isOnline = health.status === 'OK'

  if (authChecking) {
    return (
      <div className="auth-wrapper">
        <div className="auth-card" style={{ textAlign: 'center' }}>
          <h2 className="hand-font" style={{ fontSize: '26px' }}>🏪 DukaanSaathi</h2>
          <p style={{ marginTop: '8px', color: 'var(--ink-medium)', fontWeight: 600 }}>
            Aapki dukaan ka register khul raha hai...
          </p>
        </div>
      </div>
    )
  }

  if (!authUser) {
    return (
      <div className="auth-wrapper">
        <div className="auth-card">
          <div style={{ textAlign: 'center', marginBottom: '18px' }}>
            <div style={{ fontSize: '36px' }}>🏪</div>
            <h1 className="hand-font" style={{ fontSize: '30px', fontWeight: 700, color: 'var(--ink-dark)' }}>
              DukaanSaathi <span className="urdu" style={{ fontSize: '22px' }}>دکان ساتھی</span>
            </h1>
            <p style={{ fontSize: '13.5px', color: 'var(--ink-medium)', fontWeight: 600, marginTop: '4px' }}>
              Apni dukaan ka hisaab, items aur bikri mehfooz rakhne ke liye Sign In karein
            </p>
          </div>

          <div style={{ display: 'flex', gap: '8px', marginBottom: '18px' }}>
            <button
              type="button"
              className={`tab-btn ${authMode === 'login' ? 'active' : ''}`}
              style={{ flex: 1, justifyContent: 'center' }}
              onClick={() => {
                setAuthMode('login')
                setAuthError('')
              }}
            >
              🔑 Sign In
            </button>
            <button
              type="button"
              className={`tab-btn ${authMode === 'signup' ? 'active' : ''}`}
              style={{ flex: 1, justifyContent: 'center' }}
              onClick={() => {
                setAuthMode('signup')
                setAuthError('')
              }}
            >
              ✨ Naya Account
            </button>
          </div>

          <form onSubmit={handleAuthSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {authMode === 'signup' && (
              <>
                <div>
                  <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                    Dukaan Ka Naam (Shop Name)
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Al-Madina Kiryana Store"
                    value={authShopName}
                    onChange={(e) => setAuthShopName(e.target.value)}
                    className="scrap-input"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                    Aapka Naam (Owner Name)
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Bilal Ahmed"
                    value={authFullName}
                    onChange={(e) => setAuthFullName(e.target.value)}
                    className="scrap-input"
                  />
                </div>
              </>
            )}

            <div>
              <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                Email Address
              </label>
              <input
                type="email"
                required
                placeholder="shop@example.com"
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                className="scrap-input"
              />
            </div>

            <div>
              <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                Password
              </label>
              <input
                type="password"
                required
                minLength={4}
                placeholder="Kam az kam 4 characters"
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                className="scrap-input"
              />
            </div>

            {authError && (
              <div style={{ background: '#fde4e1', border: '1.5px solid var(--stamp-red)', borderRadius: '9px', padding: '9px 12px', color: 'var(--stamp-red)', fontSize: '13px', fontWeight: 700 }}>
                ⚠️ {authError}
              </div>
            )}

            <button
              type="submit"
              className="confirm-btn"
              disabled={authSubmitting}
              style={{ width: '100%', justifyContent: 'center', padding: '12px', marginTop: '4px' }}
            >
              {authSubmitting
                ? 'Intezar karein...'
                : authMode === 'signup'
                  ? '✓ Dukaan Account Banayein'
                  : '🔓 Dukaan Kholein (Sign In)'}
            </button>

            {authMode === 'login' && (
              <button
                type="button"
                className="action-btn"
                disabled={authSubmitting}
                style={{ width: '100%', padding: '10px', fontSize: '13px' }}
                onClick={() => handleAuthSubmit(null, { email: 'shop@dukaansaathi.pk', password: '1234' })}
              >
                ⚡ Demo Shop Login (shop@dukaansaathi.pk / 1234)
              </button>
            )}
          </form>

          <div style={{ marginTop: '16px', paddingTop: '12px', borderTop: '1.5px dashed #cbb89d', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: 'var(--ink-muted)', fontWeight: 700 }}>
            <span>💾 {health.storage === 'postgres' ? 'PostgreSQL Connected' : 'Local Database Ready'}</span>
            <span className={`badge ${isOnline ? 'badge-success' : 'badge-warning'}`} style={{ fontSize: '11px' }}>
              ● {isOnline ? 'Online' : health.status}
            </span>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="container">
      {/* Scrapbook Top Header */}
      <header className="header">
        <div className="logo-section">
          <h1>
            🏪 {authUser.shop_name} <span className="urdu">دکان ساتھی</span>
          </h1>
          <p>
            {t.tagline} • 👤 {authUser.full_name || authUser.email}
          </p>
        </div>
        <div className="header-controls">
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

          <button
            className="action-btn"
            style={{ padding: '6px 13px' }}
            onClick={() => {
              if (isLocked) {
                setPinModalOpen(true)
              } else {
                setIsLocked(true)
              }
            }}
            title="Lock shop counter"
          >
            {isLocked ? '🔒 Locked' : t.lockShop}
          </button>

          <button
            className="action-btn action-btn-primary"
            style={{ padding: '6px 13px' }}
            onClick={handleSignOut}
            title="Sign out"
          >
            🚪 Sign Out
          </button>

          <span className={`badge ${isOnline ? 'badge-success' : 'badge-warning'}`}>
            ● {isOnline ? (health.storage === 'postgres' ? 'Saved DB' : 'Online') : health.status}
          </span>
        </div>
      </header>

      {/* Shopkeeper PIN Lock Modal */}
      {(isLocked || pinModalOpen) && (
        <div className="modal-overlay" style={{ zIndex: 9999 }}>
          <div className="modal-content tape-top-center" style={{ maxWidth: '360px', textAlign: 'center' }}>
            <div style={{ fontSize: '34px', marginBottom: '6px' }}>🔒</div>
            <h3 className="hand-font" style={{ fontSize: '24px', fontWeight: 700, marginBottom: '4px' }}>
              Dukaan Counter Lock
            </h3>
            <p style={{ fontSize: '13px', color: 'var(--ink-medium)', marginBottom: '16px', fontWeight: 600 }}>
              Counter kholne ke liye apna PIN darj karein.
            </p>

            <form onSubmit={handleVerifyPin}>
              <input
                type="password"
                maxLength={6}
                placeholder="••••"
                value={pinInput}
                onChange={(e) => {
                  setPinInput(e.target.value)
                  setPinError('')
                }}
                className="scrap-input"
                style={{ textAlign: 'center', fontSize: '24px', letterSpacing: '8px', marginBottom: '12px' }}
                autoFocus
              />

              {pinError && (
                <div style={{ color: 'var(--stamp-red)', fontSize: '13px', fontWeight: 700, marginBottom: '12px' }}>
                  ⚠️ {pinError}
                </div>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', marginBottom: '14px' }}>
                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 'C', 0, '←'].map((keyVal, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="action-btn"
                    style={{ padding: '12px', fontSize: '16px', fontWeight: 800 }}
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

      {/* Notebook Tabs Navigation */}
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

      {/* TAB 1: Executive Dashboard & Sales Register */}
      {activeTab === 'dashboard' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {dashboardLoading && (
            <div className="scrap-card" style={{ padding: '12px 18px', fontSize: '13px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span className="pulsing-dot" /> Hisaab load ho raha hai...
            </div>
          )}

          {dashboardError && (
            <div className="scrap-card" style={{ background: '#fde4e1', padding: '12px 18px', color: 'var(--stamp-red)', fontSize: '13px', fontWeight: 700, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>⚠️ {dashboardError}</span>
              <button onClick={() => fetchDashboard()} className="action-btn" style={{ padding: '4px 12px' }}>
                Retry
              </button>
            </div>
          )}

          {/* KPI Sticky Notes */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">💰 {t.todaySales}</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-green)' }}>
                Rs. {(dashboardData?.today_sales || 0).toLocaleString()}
              </span>
              <span className="kpi-sub">
                {dashboardData?.sales_count || 0} bills darj hue
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">📈 {t.estimatedProfit}</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-blue)' }}>
                Rs. {(dashboardData?.estimated_profit || 0).toLocaleString()}
              </span>
              <span className="kpi-sub">
                Kharidari ke baad munafa
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">⚠️ {t.lowStockItems}</span>
              <span className="kpi-value" style={{ color: (dashboardData?.critical_items_count || 0) > 0 ? 'var(--stamp-red)' : 'var(--stamp-amber)' }}>
                {dashboardData?.low_stock_count || 0}
              </span>
              <span className="kpi-sub">
                {dashboardData?.critical_items_count || 0} fori mangwane wale
              </span>
            </div>

            <div className="kpi-card">
              <span className="kpi-label">📒 {t.totalUdhaar}</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-red)' }}>
                Rs. {(dashboardData?.total_udhaar || 0).toLocaleString()}
              </span>
              <span className="kpi-sub">
                {dashboardData?.udhaar_customers_count || 0} gahakon ke khate
              </span>
            </div>
          </div>

          {/* Ruled Notebook Daily Summary */}
          <div className="scrap-card tape-top-left">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
              <h3 className="hand-font" style={{ fontSize: '21px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                📝 {t.dailySummary}
              </h3>
               <button onClick={handleSeedDemo} className="action-btn action-btn-reminder" style={{ padding: '5px 12px', marginRight: '8px' }}>✨ Seed Demo Data</button>
              <button onClick={() => fetchDashboard()} className="action-btn" style={{ padding: '5px 12px' }}>
                🔄 {t.refresh}
              </button>
            </div>

            <div
              className={`ruled-note ${currentLanguage === 'urdu' ? 'urdu-text' : ''}`}
              dir={currentLanguage === 'urdu' ? 'rtl' : 'ltr'}
            >
              {currentLanguage === 'urdu'
                ? dashboardData?.daily_summary?.urdu || "آج کا خلاصہ تیار ہو رہا ہے۔"
                : dashboardData?.daily_summary?.roman_urdu || "Aaj ka daily summary tayyar ho raha hai..."}
            </div>
          </div>

          {/* Top Sellers & Quick Shortcuts */}
          <div className="dashboard-split">
            <div className="scrap-card">
              <h3 className="hand-font" style={{ fontSize: '20px', fontWeight: 700, marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                🏆 {t.topSellers}
              </h3>

              {(!dashboardData?.top_sellers || dashboardData.top_sellers.length === 0) ? (
                <div style={{ padding: '28px 16px', textAlign: 'center', color: 'var(--ink-muted)', fontSize: '14px', fontWeight: 600 }}>
                  <p>Abhi koi bikri darj nahi hui.</p>
                  <p style={{ marginTop: '6px', fontSize: '12.5px' }}>
                    Neeche "+ Nayi Bikri" dabayein ya Voice &amp; Chat se likhein.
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
                            <div style={{ fontSize: '11.5px', color: 'var(--ink-muted)' }}>{item.urdu_name}</div>
                          </td>
                          <td style={{ fontWeight: 700 }}>{item.quantity} {item.unit}</td>
                          <td style={{ color: 'var(--stamp-green)', fontWeight: 800 }}>Rs. {item.revenue?.toLocaleString()}</td>
                          <td style={{ color: 'var(--stamp-blue)', fontWeight: 800 }}>Rs. {item.profit?.toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="scrap-card-kraft tape-top-right" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <h3 className="hand-font" style={{ fontSize: '20px', fontWeight: 700 }}>📌 Rozmarra Kaam</h3>

              <div className="shortcut-card" onClick={() => setActiveTab('chat')}>
                <span style={{ fontSize: '24px' }}>🎤</span>
                <div>
                  <div style={{ fontWeight: 800, fontSize: '14px' }}>Bol Kar Sale Likhein</div>
                  <div style={{ fontSize: '12px', color: 'var(--ink-medium)' }}>Voice ya message se fori entry</div>
                </div>
              </div>

              <div className="shortcut-card" onClick={() => setActiveTab('invoice')}>
                <span style={{ fontSize: '24px' }}>🧾</span>
                <div>
                  <div style={{ fontWeight: 800, fontSize: '14px' }}>Parcha / Bill Scan Karein</div>
                  <div style={{ fontSize: '12px', color: 'var(--ink-medium)' }}>Tasveer se stock khud darj karein</div>
                </div>
              </div>

              <div className="shortcut-card" onClick={() => setActiveTab('udhaar')}>
                <span style={{ fontSize: '24px' }}>📒</span>
                <div>
                  <div style={{ fontWeight: 800, fontSize: '14px' }}>Udhaar &amp; Wasooli Khata</div>
                  <div style={{ fontSize: '12px', color: 'var(--ink-medium)' }}>Gahakon ka baqaya aur reminder</div>
                </div>
              </div>

              <div className="shortcut-card" onClick={() => setActiveTab('purchase-orders')}>
                <span style={{ fontSize: '24px' }}>📦</span>
                <div>
                  <div style={{ fontWeight: 800, fontSize: '14px' }}>Naya Maal Mangwayein</div>
                  <div style={{ fontSize: '12px', color: 'var(--ink-medium)' }}>Kam stock ki list aur order</div>
                </div>
              </div>
            </div>
          </div>

          {/* Editable Sales Register */}
          <div className="scrap-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px', marginBottom: '12px' }}>
              <h3 className="hand-font" style={{ fontSize: '21px', fontWeight: 700 }}>
                🧾 Bikriyan Register (Saved Sales)
              </h3>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button onClick={() => fetchSales()} className="action-btn" style={{ padding: '6px 12px' }}>
                  🔄 Refresh
                </button>
                <button
                  onClick={openAddSaleModal}
                  className="confirm-btn"
                  style={{ padding: '6px 14px', fontSize: '13px' }}
                  disabled={items.length === 0}
                >
                  ➕ Nayi Bikri
                </button>
              </div>
            </div>

            {sales.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '24px', color: 'var(--ink-muted)', fontWeight: 600, fontSize: '13.5px' }}>
                Abhi koi bikri save nahi hui. "+ Nayi Bikri" dabayein ya Voice &amp; Chat use karein.
              </div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="invoice-table" style={{ marginTop: '0' }}>
                  <thead>
                    <tr>
                      <th>Item</th>
                      <th>Miqdaar</th>
                      <th>Rate</th>
                      <th>Kul Raqam</th>
                      <th>Waqt</th>
                      <th>Edit / Delete</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sales.map((s) => (
                      <tr key={s.sale_id}>
                        <td>
                          <strong>{s.item_name}</strong>
                          {s.note ? <div style={{ fontSize: '11px', color: 'var(--ink-muted)' }}>{s.note}</div> : null}
                        </td>
                        <td style={{ fontWeight: 700 }}>{s.quantity} {s.unit}</td>
                        <td>Rs. {Number(s.rate || 0).toLocaleString()}</td>
                        <td style={{ fontWeight: 800, color: 'var(--stamp-green)' }}>Rs. {Number(s.total_amount || 0).toLocaleString()}</td>
                        <td style={{ fontSize: '12px', color: 'var(--ink-muted)' }}>
                          {s.timestamp ? new Date(s.timestamp).toLocaleString() : '-'}
                        </td>
                        <td>
                          <div style={{ display: 'flex', gap: '6px' }}>
                            <button className="mini-icon-btn" onClick={() => openEditSaleModal(s)}>
                              ✏️ Edit
                            </button>
                            <button className="mini-icon-btn mini-icon-btn-danger" onClick={() => handleDeleteSale(s.sale_id)}>
                              🗑️
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: Voice & Chat Notebook */}
      {activeTab === 'chat' && (
        <div className="chat-notebook">
          <div className="panel-header">
            <div className="panel-title">
              <span>💬 Dukaan Notebook &amp; Voice</span>
            </div>
            <span className="badge badge-success">Urdu &amp; Roman Urdu</span>
          </div>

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
              <div className="message-bubble message-assistant" style={{ fontStyle: 'italic' }}>
                Hisaab likh raha hoon...
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {micError && (
            <div style={{ background: '#fde4e1', borderTop: '2px solid var(--stamp-red)', padding: '9px 16px', fontSize: '13px', fontWeight: 700, color: 'var(--stamp-red)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>⚠️ {micError}</span>
              <button onClick={() => setMicError(null)} style={{ background: 'transparent', border: 'none', color: 'var(--stamp-red)', cursor: 'pointer', fontWeight: 800 }}>✕</button>
            </div>
          )}

          {isRecording && (
            <div className="listening-banner">
              <span>
                <span className="pulsing-dot" />
                Sun raha hoon... Bolne ke baad mic dobara dabayein
              </span>
              <span style={{ fontSize: '12px' }}>Recording...</span>
            </div>
          )}

          {transcribing && (
            <div style={{ background: '#e1effa', borderTop: '1.5px solid var(--stamp-blue)', padding: '8px 16px', fontSize: '13px', fontWeight: 700, color: 'var(--stamp-blue)' }}>
              Awaaz likhi ja rahi hai...
            </div>
          )}

          <div className="chips-container">
            {quickPrompts.map((p, i) => (
              <button key={i} className="chip" onClick={() => setInputVal(p)} disabled={loading}>
                {p}
              </button>
            ))}
          </div>

          <form
            className="chat-input-area"
            onSubmit={(e) => {
              e.preventDefault()
              handleSend()
            }}
          >
            <button
              type="button"
              className={`mic-btn ${isRecording ? 'recording' : ''}`}
              onClick={toggleRecording}
              title={isRecording ? "Stop recording" : "Bol kar likhein"}
              disabled={loading || transcribing}
            >
              {isRecording ? '⏹' : '🎤'}
            </button>

            <input
              type="text"
              className="chat-input"
              placeholder="Bikri, stock ya udhaar likhein (e.g. 2 kilo cheeni bik gayi)..."
              value={inputVal}
              dir={isUrduText(inputVal) ? 'rtl' : 'ltr'}
              onChange={(e) => setInputVal(e.target.value)}
              disabled={loading}
            />

            <button
              type="submit"
              className="send-btn"
              disabled={loading || !inputVal.trim()}
            >
              Bhejo
            </button>
          </form>
        </div>
      )}

      {/* TAB 3: Wholesale Bill / Parcha Scanner */}
      {activeTab === 'invoice' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="scrap-card tape-top-left">
            <h2 className="hand-font" style={{ fontSize: '24px', fontWeight: 700 }}>
              🧾 Wholesale Bill / Parcha Scanner
            </h2>
            <p style={{ color: 'var(--ink-medium)', fontSize: '13.5px', fontWeight: 600, marginTop: '4px' }}>
              Bill ya hath se likhe parche ki tasveer upload karein. Items check aur tasdeeq karne ke baad hi stock mein shamil honge.
            </p>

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
              <p className="hand-font" style={{ fontSize: '21px', fontWeight: 700, color: 'var(--ink-dark)' }}>
                📷 Bill ya Parcha ki Tasveer Upload Karein
              </p>
              <p style={{ fontSize: '12.5px', color: 'var(--ink-muted)', marginTop: '4px', fontWeight: 600 }}>
                PNG, JPG, ya WEBP photo chunein
              </p>
            </div>

            {invoiceError && (
              <div style={{ marginTop: '14px', background: '#fde4e1', border: '1.5px solid var(--stamp-red)', borderRadius: '10px', padding: '10px 14px', color: 'var(--stamp-red)', fontSize: '13px', fontWeight: 700 }}>
                ⚠️ {invoiceError}
              </div>
            )}
          </div>

          {invoiceLoading && (
            <div className="scrap-card" style={{ textAlign: 'center', padding: '36px', color: 'var(--stamp-blue)' }}>
              <h3 className="hand-font" style={{ fontSize: '22px' }}>Bill parha ja raha hai...</h3>
            </div>
          )}

          {extractedInvoice && !invoiceLoading && (
            <div className="invoice-review-grid">
              <div className="polaroid-frame">
                <h3 className="hand-font" style={{ fontSize: '19px', marginBottom: '10px', color: 'var(--ink-dark)' }}>
                  📄 Bill Ki Tasveer
                </h3>
                {extractedInvoice.image_url ? (
                  <img
                    src={extractedInvoice.image_url}
                    alt="Invoice"
                    style={{ width: '100%', borderRadius: '6px', border: '1.5px solid var(--ink-dark)', objectFit: 'contain' }}
                  />
                ) : (
                  <div style={{ height: '240px', background: 'var(--paper-warm)', borderRadius: '6px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--ink-muted)', fontWeight: 700 }}>
                    Bill Mehfooz Hai
                  </div>
                )}
                <div style={{ marginTop: '12px', fontSize: '13px', color: 'var(--ink-medium)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div><strong>Supplier:</strong> {extractedInvoice.supplier_name}</div>
                  <div><strong>Bill #:</strong> {extractedInvoice.invoice_number}</div>
                  <div><strong>Date:</strong> {extractedInvoice.invoice_date}</div>
                  <div><strong>Total:</strong> Rs. {extractedInvoice.total_amount?.toLocaleString()}</div>
                </div>
              </div>

              <div className="scrap-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
                  <h3 className="hand-font" style={{ fontSize: '22px', fontWeight: 700 }}>
                    Parhe Gaye Items ({editableLines.length})
                  </h3>
                  <span style={{ fontSize: '12.5px', color: 'var(--ink-muted)', fontWeight: 600 }}>
                    Zaroorat ho to miqdaar ya rate durust karein
                  </span>
                </div>

                <div style={{ overflowX: 'auto' }}>
                  <table className="invoice-table">
                    <thead>
                      <tr>
                        <th>Item</th>
                        <th>Dukaan Match</th>
                        <th>Check</th>
                        <th>Qty</th>
                        <th>Unit</th>
                        <th>Rate (PKR)</th>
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
                            <div style={{ fontSize: '11px', color: 'var(--ink-muted)', marginTop: '3px' }}>
                              {line.raw_text}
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
                                  Naya Item
                                </span>
                                <div>
                                  <label style={{ fontSize: '11.5px', color: 'var(--stamp-blue)', fontWeight: 700, cursor: 'pointer' }}>
                                    <input
                                      type="checkbox"
                                      checked={line.create_new || false}
                                      onChange={() => handleToggleCreateNew(idx)}
                                      style={{ marginRight: '4px' }}
                                    />
                                    + Naya Shamil Karein
                                  </label>
                                </div>
                              </div>
                            )}
                          </td>
                          <td>
                            {line.low_confidence ? (
                              <span className="badge badge-danger" style={{ fontSize: '11px' }}>
                                ⚠️ Check karein
                              </span>
                            ) : (
                              <span className="badge badge-success" style={{ fontSize: '11px' }}>
                                ✓ Saaf
                              </span>
                            )}
                          </td>
                          <td style={{ width: '82px' }}>
                            <input
                              type="number"
                              className="table-input"
                              value={line.quantity}
                              onChange={(e) => handleLineChange(idx, 'quantity', parseFloat(e.target.value) || 0)}
                            />
                          </td>
                          <td style={{ width: '86px' }}>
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
                          <td style={{ width: '98px' }}>
                            <input
                              type="number"
                              className="table-input"
                              value={line.unit_cost}
                              onChange={(e) => handleLineChange(idx, 'unit_cost', parseFloat(e.target.value) || 0)}
                            />
                          </td>
                          <td style={{ fontWeight: 800, color: 'var(--stamp-green)' }}>
                            Rs. {(line.quantity * line.unit_cost).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div style={{ marginTop: '18px', display: 'flex', justifyContent: 'flex-end' }}>
                  <button
                    className="confirm-btn"
                    onClick={handleConfirmInvoice}
                    disabled={invoiceLoading || confirmStatus?.success}
                  >
                    ✓ Tasdeeq Karein &amp; Stock Mein Jorein
                  </button>
                </div>

                {confirmStatus && (
                  <div style={{ marginTop: '16px', background: '#e1f5e9', border: '2px solid var(--stamp-green)', borderRadius: '12px', padding: '14px 16px' }}>
                    <h4 style={{ color: 'var(--stamp-green)', fontSize: '14px', fontWeight: 800, marginBottom: '8px' }}>
                      ✓ {confirmStatus.message}
                    </h4>
                    <div style={{ fontSize: '13px', color: 'var(--ink-dark)' }}>
                      {confirmStatus.applied_items?.map((item, idx) => (
                        <div key={idx} style={{ marginTop: '4px', fontWeight: 600 }}>
                          • <strong>{item.item_name}</strong>: +{item.quantity_added} {item.unit} shamil (Ab kul: {item.new_stock} {item.unit})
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

      {/* TAB 4: Udhaar Khata */}
      {activeTab === 'udhaar' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">💳 Kul Baqaya Udhaar</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-red)' }}>
                Rs. {customers.reduce((sum, c) => sum + (c.current_balance > 0 ? c.current_balance : 0), 0).toLocaleString()}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">👥 Kul Gahak</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-blue)' }}>
                {customers.length}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">⚠️ Baqaya Wale Khate</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-amber)' }}>
                {customers.filter(c => c.current_balance > 0).length}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">✅ Hisaab Barabar</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-green)' }}>
                {customers.filter(c => c.current_balance <= 0).length}
              </span>
            </div>
          </div>

          <div className="scrap-card" style={{ padding: '14px 18px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '220px' }}>
              <span style={{ fontSize: '18px' }}>🔍</span>
              <input
                type="text"
                placeholder="Gahak ka naam ya phone talash karein..."
                value={customerSearch}
                onChange={(e) => setCustomerSearch(e.target.value)}
                className="scrap-input"
              />
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button onClick={() => fetchCustomers()} className="action-btn" style={{ padding: '10px 14px' }}>
                🔄 Refresh
              </button>
              <button onClick={openAddCustomerModal} className="confirm-btn" style={{ padding: '9px 16px', fontSize: '13.5px' }}>
                ➕ Naya Gahak
              </button>
            </div>
          </div>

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
                        <div className="customer-name" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span>{c.name}</span>
                          <button
                            className="mini-icon-btn"
                            onClick={() => openEditCustomerModal(c)}
                            title="Edit gahak"
                          >
                            ✏️
                          </button>
                        </div>
                        <div className="customer-urdu-name urdu-text" style={{ textAlign: 'left', lineHeight: 1.4 }}>
                          {c.urdu_name}
                        </div>
                        <div className="customer-phone">📞 {c.phone || 'Phone nahi'}</div>
                      </div>
                      <span className={`badge ${hasBalance ? 'badge-danger' : 'badge-success'}`}>
                        {hasBalance ? 'Baqaya Baqi' : '✓ Cleared'}
                      </span>
                    </div>

                    <div className="customer-balance-box">
                      <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--ink-medium)' }}>Baqaya (بقایا):</span>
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

          {/* MODAL: Add/Edit Customer */}
          {customerFormModal && (
            <div className="modal-overlay" onClick={() => setCustomerFormModal(false)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 className="hand-font" style={{ fontSize: '22px' }}>
                    {editingCustomerRecord ? '✏️ Gahak Ki Tafseel Badlein' : '➕ Naya Gahak Khata'}
                  </h3>
                  <button className="close-btn" onClick={() => setCustomerFormModal(false)}>✕</button>
                </div>
                <form onSubmit={handleSaveCustomerForm} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                      Naam (English / Roman)
                    </label>
                    <input
                      type="text"
                      required
                      value={customerForm.name}
                      onChange={(e) => setCustomerForm({ ...customerForm, name: e.target.value })}
                      className="scrap-input"
                      placeholder="e.g. Hamza"
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                      Urdu Naam (Optional)
                    </label>
                    <input
                      type="text"
                      value={customerForm.urdu_name}
                      onChange={(e) => setCustomerForm({ ...customerForm, urdu_name: e.target.value })}
                      className="scrap-input"
                      placeholder="حمزہ"
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                      Phone Number
                    </label>
                    <input
                      type="text"
                      value={customerForm.phone}
                      onChange={(e) => setCustomerForm({ ...customerForm, phone: e.target.value })}
                      className="scrap-input"
                      placeholder="+923001234567"
                    />
                  </div>
                  {!editingCustomerRecord && (
                    <div>
                      <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                        Shuruwati Baqaya (PKR)
                      </label>
                      <input
                        type="number"
                        value={customerForm.current_balance}
                        onChange={(e) => setCustomerForm({ ...customerForm, current_balance: e.target.value })}
                        className="scrap-input"
                      />
                    </div>
                  )}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px' }}>
                    {editingCustomerRecord ? (
                      <button
                        type="button"
                        className="action-btn action-btn-primary"
                        onClick={() => handleDeleteCustomer(editingCustomerRecord)}
                      >
                        🗑️ Delete
                      </button>
                    ) : <span />}
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button type="button" className="action-btn" onClick={() => setCustomerFormModal(false)}>
                        Cancel
                      </button>
                      <button type="submit" className="confirm-btn" disabled={actionLoading}>
                        ✓ Save Karein
                      </button>
                    </div>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* MODAL 1: Add Udhaar */}
          {modalType === 'udhaar' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 className="hand-font" style={{ fontSize: '21px', color: 'var(--stamp-red)' }}>
                    ➕ Udhaar Likhein: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ marginBottom: '14px', fontSize: '13.5px', color: 'var(--ink-medium)', fontWeight: 600 }}>
                  Maujooda Baqaya: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
                      Raqam (PKR):
                    </label>
                    <input
                      type="number"
                      placeholder="e.g. 500"
                      value={amountInput}
                      onChange={(e) => setAmountInput(e.target.value)}
                      className="scrap-input"
                      autoFocus
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
                      Tafseel / Note (Optional):
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Cheeni aur ghee"
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      className="scrap-input"
                    />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                    <button className="action-btn" onClick={() => setModalType(null)} style={{ padding: '8px 16px' }}>
                      Cancel
                    </button>
                    <button
                      className="confirm-btn"
                      onClick={handleCustomerUdhaar}
                      disabled={!amountInput || actionLoading}
                      style={{ background: 'var(--stamp-red)', padding: '8px 20px' }}
                    >
                      {actionLoading ? 'Likh raha hai...' : '✓ Udhaar Darj Karein'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* MODAL 2: Record Payment */}
          {modalType === 'payment' && selectedCustomer && (
            <div className="modal-overlay" onClick={() => setModalType(null)}>
              <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                  <h3 className="hand-font" style={{ fontSize: '21px', color: 'var(--stamp-green)' }}>
                    💳 Wasooli Likhein: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ marginBottom: '14px', fontSize: '13.5px', color: 'var(--ink-medium)', fontWeight: 600 }}>
                  Maujooda Baqaya: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
                      Wasool Raqam (PKR):
                    </label>
                    <input
                      type="number"
                      placeholder="e.g. 200"
                      value={amountInput}
                      onChange={(e) => setAmountInput(e.target.value)}
                      className="scrap-input"
                      autoFocus
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
                      Note (Optional):
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Cash wasooli"
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      className="scrap-input"
                    />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                    <button className="action-btn" onClick={() => setModalType(null)} style={{ padding: '8px 16px' }}>
                      Cancel
                    </button>
                    <button
                      className="confirm-btn"
                      onClick={handleCustomerPayment}
                      disabled={!amountInput || actionLoading}
                      style={{ padding: '8px 20px' }}
                    >
                      {actionLoading ? 'Likh raha hai...' : '✓ Wasooli Darj Karein'}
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
                  <h3 className="hand-font" style={{ fontSize: '21px', color: 'var(--stamp-blue)' }}>
                    📜 Khata Tafseel: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>
                <div style={{ fontSize: '13.5px', color: 'var(--ink-medium)', marginBottom: '12px', fontWeight: 700 }}>
                  Kul Baqaya: <strong style={{ color: selectedCustomer.current_balance > 0 ? 'var(--stamp-red)' : 'var(--stamp-green)' }}>
                    Rs. {selectedCustomer.current_balance.toLocaleString()}
                  </strong>
                </div>
                <div className="tx-timeline">
                  {(!selectedCustomer.history || selectedCustomer.history.length === 0) ? (
                    <div style={{ padding: '20px', textAlign: 'center', color: 'var(--ink-muted)' }}>
                      Koi pichli entry maujood nahi hai.
                    </div>
                  ) : (
                    selectedCustomer.history.map((tx, idx) => {
                      const isUdhaar = tx.type === 'udhaar'
                      return (
                        <div key={idx} className="tx-item">
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <span className={`badge ${isUdhaar ? 'badge-danger' : 'badge-success'}`} style={{ fontSize: '11px' }}>
                                {isUdhaar ? '+ UDHAAR' : '- WASOOLI'}
                              </span>
                              <strong style={{ fontSize: '14.5px' }}>
                                Rs. {tx.amount.toLocaleString()}
                              </strong>
                            </div>
                            <div style={{ fontSize: '12px', color: 'var(--ink-muted)', marginTop: '4px', fontWeight: 600 }}>
                              {tx.note || 'Entry'} • {new Date(tx.timestamp).toLocaleString()}
                            </div>
                          </div>
                          <div style={{ textAlign: 'right', fontSize: '12px', color: 'var(--ink-muted)' }}>
                            <div>Baqaya:</div>
                            <div style={{ fontWeight: 800, color: 'var(--ink-dark)' }}>Rs. {tx.new_balance.toLocaleString()}</div>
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
                  <h3 className="hand-font" style={{ fontSize: '21px', color: 'var(--stamp-blue)' }}>
                    💬 Yaad Dahani Paigham: {selectedCustomer.name}
                  </h3>
                  <button className="close-btn" onClick={() => setModalType(null)}>✕</button>
                </div>

                <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                  <button
                    className={`tab-btn ${reminderLang === 'roman_urdu' ? 'active' : ''}`}
                    style={{ padding: '6px 14px', fontSize: '12.5px' }}
                    onClick={() => switchReminderLang('roman_urdu')}
                  >
                    Roman Urdu
                  </button>
                  <button
                    className={`tab-btn ${reminderLang === 'urdu' ? 'active' : ''}`}
                    style={{ padding: '6px 14px', fontSize: '12.5px' }}
                    onClick={() => switchReminderLang('urdu')}
                  >
                    اردو (Urdu)
                  </button>
                </div>

                {actionLoading ? (
                  <div style={{ padding: '24px', textAlign: 'center', color: 'var(--ink-muted)', fontWeight: 700 }}>
                    Paigham tayyar ho raha hai...
                  </div>
                ) : (
                  <div>
                    <div
                      className={`reminder-box ${reminderLang === 'urdu' ? 'urdu-text' : ''}`}
                      dir={reminderLang === 'urdu' ? 'rtl' : 'ltr'}
                    >
                      {reminderDraft?.reminder_text}
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '14px', flexWrap: 'wrap', gap: '8px' }}>
                      <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--ink-medium)' }}>
                        Baqaya: <strong>Rs. {selectedCustomer.current_balance.toLocaleString()}</strong>
                      </div>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button
                          className="action-btn"
                          onClick={copyReminderToClipboard}
                          style={{ background: copiedReminder ? '#dff5e7' : undefined, color: copiedReminder ? 'var(--stamp-green)' : undefined, padding: '8px 14px' }}
                        >
                          {copiedReminder ? '✓ Copy Ho Gaya!' : '📋 Copy Karein'}
                        </button>
                        {selectedCustomer.phone && (
                          <a
                            href={`https://wa.me/${selectedCustomer.phone.replace(/[^0-9]/g, '')}?text=${encodeURIComponent(reminderDraft?.reminder_text || '')}`}
                            target="_blank"
                            rel="noreferrer"
                            className="action-btn action-btn-success"
                            style={{ textDecoration: 'none', padding: '8px 14px' }}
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

      {/* TAB 5: Purchase Orders & Stock Forecast */}
      {activeTab === 'purchase-orders' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">📦 Kul Cheezein</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-blue)' }}>
                {stockForecast?.total_items || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">⚠️ Mangwane Wali Cheezein</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-amber)' }}>
                {stockForecast?.reorder_needed_count || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">🔴 Fori Zaroorat</span>
              <span className="kpi-value" style={{ color: 'var(--stamp-red)' }}>
                {stockForecast?.reorder_items?.filter(r => r.urgency === 'critical').length || 0}
              </span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">📋 Purchase Orders</span>
              <span className="kpi-value" style={{ color: 'var(--ink-dark)' }}>
                {purchaseOrders.length}
              </span>
            </div>
          </div>

          <div className="scrap-card tape-top-left">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', flexWrap: 'wrap', gap: '10px' }}>
              <h3 className="hand-font" style={{ fontSize: '22px', fontWeight: 700 }}>📊 Stock Kitne Din Chalega</h3>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button onClick={() => fetchStockForecast()} className="action-btn" style={{ padding: '7px 14px' }}>
                  🔄 Refresh
                </button>
                <button
                  className="confirm-btn"
                  onClick={handleDraftPO}
                  disabled={poLoading}
                  style={{ padding: '8px 18px', fontSize: '13.5px' }}
                >
                  {poLoading ? 'Tayyar ho raha hai...' : '📦 Naya Order Draft Karein'}
                </button>
              </div>
            </div>

            <div style={{ overflowX: 'auto' }}>
              <table className="invoice-table forecast-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Maujooda Stock</th>
                    <th>Rozana Bikri</th>
                    <th>Din Baqi</th>
                    <th>Supplier</th>
                    <th>Haalat</th>
                  </tr>
                </thead>
                <tbody>
                  {(stockForecast?.all_forecasts || []).map((fc, idx) => (
                    <tr key={idx} className={fc.needs_reorder ? 'row-flagged' : ''}>
                      <td>
                        <strong>{fc.name}</strong>
                        <div style={{ fontSize: '11.5px', color: 'var(--ink-muted)' }}>{fc.urdu_name}</div>
                      </td>
                      <td style={{ fontWeight: 700 }}>{fc.current_stock} {fc.unit}</td>
                      <td>{fc.daily_sales_rate} {fc.unit}/day</td>
                      <td style={{ fontWeight: 800, color: fc.urgency === 'critical' ? 'var(--stamp-red)' : fc.urgency === 'warning' ? 'var(--stamp-amber)' : 'var(--stamp-green)' }}>
                        {fc.days_left} din
                      </td>
                      <td style={{ fontSize: '12.5px', color: 'var(--ink-medium)' }}>{fc.supplier_name}</td>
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

          <div className="scrap-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <h3 className="hand-font" style={{ fontSize: '22px', fontWeight: 700 }}>📋 Purchase Orders</h3>
              <button onClick={() => fetchPurchaseOrders()} className="action-btn" style={{ padding: '6px 14px' }}>
                🔄 Refresh Orders
              </button>
            </div>

            {purchaseOrders.length === 0 ? (
              <div style={{ textAlign: 'center', color: 'var(--ink-muted)', padding: '32px', fontWeight: 600 }}>
                <p>Abhi koi Purchase Order nahi hai.</p>
                <p style={{ fontSize: '12.5px', marginTop: '6px' }}>Kam stock hone par "Naya Order Draft Karein" dabayein.</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {purchaseOrders.map((po) => {
                  const statusClass = po.status === 'approved' ? 'badge-success' : po.status === 'rejected' ? 'badge-danger' : 'badge-warning'
                  return (
                    <div key={po.po_id || po.id} className="po-card">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
                        <div>
                          <div className="hand-font" style={{ fontSize: '20px', fontWeight: 700 }}>
                            📦 {po.supplier_name}
                          </div>
                          <div style={{ fontSize: '12px', color: 'var(--ink-muted)', marginTop: '2px', fontWeight: 600 }}>
                            Order #{po.po_id || po.id} • {new Date(po.created_at).toLocaleString()}
                          </div>
                        </div>
                        <span className={`badge ${statusClass}`}>
                          {po.status === 'pending_approval' ? '⏳ Manzoori Baqi' : po.status === 'approved' ? '✅ Approved' : '❌ Rejected'}
                        </span>
                      </div>

                      <div style={{ overflowX: 'auto', marginBottom: '12px' }}>
                        <table className="invoice-table" style={{ marginTop: '0' }}>
                          <thead>
                            <tr>
                              <th>Item</th>
                              <th>Maujooda Stock</th>
                              <th>Din Baqi</th>
                              <th>Mangwana Hai</th>
                              <th>Rate</th>
                              <th>Kul Raqam</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(po.items || []).map((item, idx) => (
                              <tr key={idx}>
                                <td>
                                  <strong>{item.item_name}</strong>
                                  <div style={{ fontSize: '11.5px', color: 'var(--ink-muted)' }}>{item.urdu_name}</div>
                                </td>
                                <td>{item.current_stock} {item.unit}</td>
                                <td style={{ color: item.days_left <= 1 ? 'var(--stamp-red)' : 'var(--stamp-amber)', fontWeight: 700 }}>
                                  {item.days_left} din
                                </td>
                                <td style={{ fontWeight: 800, color: 'var(--stamp-blue)' }}>{item.suggested_quantity} {item.unit}</td>
                                <td>Rs. {item.unit_cost?.toLocaleString()}</td>
                                <td style={{ fontWeight: 800, color: 'var(--stamp-green)' }}>Rs. {item.line_total?.toLocaleString()}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>

                      <div className="ruled-note" style={{ fontSize: '13.5px', lineHeight: '26px', marginBottom: '12px', padding: '10px 14px' }}>
                        💡 {po.one_sentence_explanation}
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                        <div className="hand-font" style={{ fontSize: '21px', fontWeight: 700 }}>
                          Kul Andazan Kharch: Rs. {po.total_estimated_cost?.toLocaleString()}
                        </div>
                        {po.status === 'pending_approval' && (
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <button
                              className="action-btn action-btn-success"
                              style={{ padding: '8px 18px', fontWeight: 800 }}
                              onClick={() => handleApprovePO(po.po_id || po.id)}
                              disabled={poLoading}
                            >
                              ✅ Approve
                            </button>
                            <button
                              className="action-btn action-btn-primary"
                              style={{ padding: '8px 18px', fontWeight: 800 }}
                              onClick={() => handleRejectPO(po.po_id || po.id)}
                              disabled={poLoading}
                            >
                              ❌ Reject
                            </button>
                          </div>
                        )}
                        {po.status === 'approved' && po.approved_by && (
                          <div style={{ fontSize: '12.5px', fontWeight: 700, color: 'var(--stamp-green)' }}>
                            ✓ Manzoor shuda • {po.approved_at ? new Date(po.approved_at).toLocaleString() : ''}
                          </div>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Pinned Editable Store Stock Shelf */}
      <div className="stock-bar">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
          <h3 className="hand-font" style={{ fontSize: '21px', color: 'var(--ink-dark)' }}>
            📦 Dukaan Ka Maujooda Stock ({items.length} Items)
          </h3>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button onClick={() => fetchItems()} className="action-btn" style={{ padding: '5px 12px' }}>
              🔄 Refresh
            </button>
            <button onClick={openAddItemModal} className="confirm-btn" style={{ padding: '6px 14px', fontSize: '13px' }}>
              ➕ Naya Item
            </button>
          </div>
        </div>
        <div className="stock-grid">
          {items.map((item) => (
            <div key={item.id} className="stock-item-pill">
              <div className="stock-item-name">{item.name} ({item.urdu_name})</div>
              <div className="stock-item-qty">{item.stock_quantity} {item.unit}</div>
              <div style={{ fontSize: '11px', color: 'var(--ink-muted)', fontWeight: 700 }}>
                Rate: Rs. {item.selling_price}
              </div>
              <div className="stock-item-actions">
                <button className="mini-icon-btn" onClick={() => openEditItemModal(item)}>
                  ✏️ Edit
                </button>
                <button className="mini-icon-btn mini-icon-btn-danger" onClick={() => handleDeleteItem(item.id, item.name)}>
                  🗑️
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* MODAL: Add / Edit Store Item */}
      {itemModalOpen && (
        <div className="modal-overlay" onClick={() => setItemModalOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="hand-font" style={{ fontSize: '22px' }}>
                {editingItem ? `✏️ Edit Item: ${editingItem.name}` : '➕ Store Mein Naya Item Jorein'}
              </h3>
              <button className="close-btn" onClick={() => setItemModalOpen(false)}>✕</button>
            </div>
            <form onSubmit={handleSaveItem} style={{ display: 'flex', flexDirection: 'column', gap: '11px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Item Name</label>
                  <input
                    type="text"
                    required
                    value={itemForm.name}
                    onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })}
                    className="scrap-input"
                    placeholder="e.g. Cheeni"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Urdu Name</label>
                  <input
                    type="text"
                    value={itemForm.urdu_name}
                    onChange={(e) => setItemForm({ ...itemForm, urdu_name: e.target.value })}
                    className="scrap-input"
                    placeholder="چینی"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Stock Qty</label>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={itemForm.stock_quantity}
                    onChange={(e) => setItemForm({ ...itemForm, stock_quantity: e.target.value })}
                    className="scrap-input"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Unit</label>
                  <select
                    value={itemForm.unit}
                    onChange={(e) => setItemForm({ ...itemForm, unit: e.target.value })}
                    className="scrap-input"
                  >
                    <option value="kg">kg</option>
                    <option value="packet">packet</option>
                    <option value="liter">liter</option>
                    <option value="bottle">bottle</option>
                    <option value="bag">bag</option>
                    <option value="piece">piece</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Low Alert</label>
                  <input
                    type="number"
                    step="0.1"
                    value={itemForm.low_stock_threshold}
                    onChange={(e) => setItemForm({ ...itemForm, low_stock_threshold: e.target.value })}
                    className="scrap-input"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Cost Price (PKR)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={itemForm.cost_price}
                    onChange={(e) => setItemForm({ ...itemForm, cost_price: e.target.value })}
                    className="scrap-input"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Selling Price (PKR)</label>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={itemForm.selling_price}
                    onChange={(e) => setItemForm({ ...itemForm, selling_price: e.target.value })}
                    className="scrap-input"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Supplier</label>
                  <input
                    type="text"
                    value={itemForm.supplier_name}
                    onChange={(e) => setItemForm({ ...itemForm, supplier_name: e.target.value })}
                    className="scrap-input"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12px', fontWeight: 700, display: 'block', marginBottom: '4px' }}>Category</label>
                  <input
                    type="text"
                    value={itemForm.category}
                    onChange={(e) => setItemForm({ ...itemForm, category: e.target.value })}
                    className="scrap-input"
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                <button type="button" className="action-btn" onClick={() => setItemModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="confirm-btn" disabled={itemSaving}>
                  {itemSaving ? 'Saving...' : '✓ Save Karein'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: Add / Edit Sale */}
      {saleModalOpen && (
        <div className="modal-overlay" onClick={() => setSaleModalOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="hand-font" style={{ fontSize: '22px' }}>
                {editingSale ? `✏️ Edit Sale: ${editingSale.item_name}` : '➕ Nayi Bikri Darj Karein'}
              </h3>
              <button className="close-btn" onClick={() => setSaleModalOpen(false)}>✕</button>
            </div>
            <form onSubmit={handleSaveSale} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {!editingSale && (
                <div>
                  <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                    Item Chunein
                  </label>
                  <select
                    value={saleForm.item_id}
                    onChange={(e) => {
                      const chosen = items.find(it => it.id === e.target.value)
                      const rate = chosen ? Number(chosen.selling_price || 0) : 0
                      const qty = parseFloat(saleForm.quantity) || 1
                      setSaleForm({
                        ...saleForm,
                        item_id: e.target.value,
                        rate: String(rate),
                        total_amount: String(rate * qty)
                      })
                    }}
                    className="scrap-input"
                  >
                    {items.map(it => (
                      <option key={it.id} value={it.id}>
                        {it.name} ({it.stock_quantity} {it.unit} available) — Rs. {it.selling_price}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                    Miqdaar (Qty)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    required
                    value={saleForm.quantity}
                    onChange={(e) => {
                      const q = e.target.value
                      const r = parseFloat(saleForm.rate) || 0
                      setSaleForm({
                        ...saleForm,
                        quantity: q,
                        total_amount: String(Math.round((parseFloat(q) || 0) * r * 100) / 100)
                      })
                    }}
                    className="scrap-input"
                  />
                </div>
                <div>
                  <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                    Rate (PKR)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    required
                    value={saleForm.rate}
                    onChange={(e) => {
                      const r = e.target.value
                      const q = parseFloat(saleForm.quantity) || 0
                      setSaleForm({
                        ...saleForm,
                        rate: r,
                        total_amount: String(Math.round(q * (parseFloat(r) || 0) * 100) / 100)
                      })
                    }}
                    className="scrap-input"
                  />
                </div>
              </div>

              <div>
                <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                  Kul Raqam (Total PKR)
                </label>
                <input
                  type="number"
                  step="0.1"
                  required
                  value={saleForm.total_amount}
                  onChange={(e) => setSaleForm({ ...saleForm, total_amount: e.target.value })}
                  className="scrap-input"
                />
              </div>

              <div>
                <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '5px' }}>
                  Note (Optional)
                </label>
                <input
                  type="text"
                  value={saleForm.note}
                  onChange={(e) => setSaleForm({ ...saleForm, note: e.target.value })}
                  className="scrap-input"
                  placeholder="e.g. Cash sale"
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                <button type="button" className="action-btn" onClick={() => setSaleModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="confirm-btn" disabled={saleSaving}>
                  {saleSaving ? 'Saving...' : '✓ Save Bikri'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
