import { useEffect, useState } from 'react'
import './App.css'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8080').replace(/\/+$/, '')

function getDefaultDate() {
  const date = new Date()
  date.setDate(date.getDate() + 1)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

async function request(path, { method = 'GET', token, body } = {}) {
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    })
  } catch {
    throw new Error('Tidak dapat terhubung ke API Gateway. Periksa alamat API dan koneksi jaringan.')
  }

  const responseText = await response.text()
  let result = null
  if (responseText) {
    try {
      result = JSON.parse(responseText)
    } catch {
      if (response.ok) throw new Error('Respons API tidak valid (JSON tidak dapat dibaca).')
    }
  }

  if (!response.ok) {
    throw new Error(result?.message || `Request failed (${response.status})`)
  }

  if (!result || typeof result !== 'object' || Array.isArray(result) || result.success !== true) {
    throw new Error('Respons API tidak valid. Silakan coba lagi atau hubungi administrator.')
  }

  return result
}

function getArrayData(result, label) {
  if (!Array.isArray(result.data)) {
    throw new Error(`Format respons ${label} tidak valid.`)
  }
  return result.data
}

function formatTime(value) {
  return typeof value === 'string' ? value.slice(0, 5) : value
}

function App() {
  const [token, setToken] = useState('')
  const [user, setUser] = useState(null)
  const [authMode, setAuthMode] = useState('login')
  const [authForm, setAuthForm] = useState({ name: '', email: '', password: '' })
  const [rooms, setRooms] = useState([])
  const [bookings, setBookings] = useState([])
  const [bookingForm, setBookingForm] = useState({
    room_id: '',
    booking_date: getDefaultDate(),
    start_time: '09:00',
    end_time: '10:00',
    purpose: '',
  })
  const [availability, setAvailability] = useState(null)
  const [editingId, setEditingId] = useState('')
  const [purposeDraft, setPurposeDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [dashboardLoading, setDashboardLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    if (!token) return undefined

    let active = true
    async function loadDashboard() {
      setBusy(true)
      setDashboardLoading(true)
      setError('')
      try {
        const [roomResult, bookingResult] = await Promise.all([
          request('/api/rooms', { token }),
          request('/api/bookings', { token }),
        ])
        if (!active) return
        const activeRooms = getArrayData(roomResult, 'daftar ruangan').filter((room) => room.status)
        const loadedBookings = getArrayData(bookingResult, 'riwayat booking')
        setRooms(activeRooms)
        setBookings(loadedBookings)
        if (activeRooms.length > 0) {
          setBookingForm((current) => ({
            ...current,
            room_id: current.room_id || String(activeRooms[0].id),
          }))
        }
      } catch (requestError) {
        if (active) setError(requestError.message)
      } finally {
        if (active) {
          setBusy(false)
          setDashboardLoading(false)
        }
      }
    }

    loadDashboard()
    return () => {
      active = false
    }
  }, [token])

  async function refreshBookings() {
    setBusy(true)
    setError('')
    try {
      const result = await request('/api/bookings', { token })
      setBookings(getArrayData(result, 'riwayat booking'))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleAuthSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (authMode === 'register') {
        await request('/api/auth/register', {
          method: 'POST',
          body: authForm,
        })
        setAuthMode('login')
        setAuthForm((current) => ({ ...current, password: '' }))
        setNotice('Registrasi berhasil. Silakan masuk dengan akun baru.')
      } else {
        const result = await request('/api/auth/login', {
          method: 'POST',
          body: { email: authForm.email, password: authForm.password },
        })
        if (
          !result.data ||
          typeof result.data.token !== 'string' ||
          !result.data.user ||
          typeof result.data.user !== 'object'
        ) {
          throw new Error('Respons login tidak berisi sesi pengguna yang valid.')
        }
        setToken(result.data.token)
        setUser(result.data.user)
        setAuthForm({ name: '', email: '', password: '' })
      }
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleAvailability(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')
    setAvailability(null)
    try {
      const query = new URLSearchParams({
        room_id: bookingForm.room_id,
        booking_date: bookingForm.booking_date,
        start_time: bookingForm.start_time,
        end_time: bookingForm.end_time,
      })
      const result = await request(`/api/bookings/availability?${query}`, { token })
      if (typeof result.available !== 'boolean') {
        throw new Error('Respons pemeriksaan ketersediaan tidak valid.')
      }
      setAvailability(result.available)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleBookingSubmit(event) {
    event.preventDefault()
    if (availability !== true) return

    setBusy(true)
    setError('')
    setNotice('')
    try {
      await request('/api/bookings', {
        method: 'POST',
        token,
        body: {
          ...bookingForm,
          room_id: Number(bookingForm.room_id),
        },
      })
      setNotice('Booking berhasil dibuat.')
      setAvailability(null)
      setBookingForm((current) => ({ ...current, purpose: '' }))
      await refreshBookings()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleUpdate(event, bookingId) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await request(`/api/bookings/${bookingId}`, {
        method: 'PATCH',
        token,
        body: { purpose: purposeDraft },
      })
      setEditingId('')
      setNotice('Tujuan booking berhasil diperbarui.')
      await refreshBookings()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleCancel(bookingId) {
    if (!window.confirm('Batalkan booking ini?')) return

    setBusy(true)
    setError('')
    setNotice('')
    try {
      await request(`/api/bookings/${bookingId}`, { method: 'DELETE', token })
      setNotice('Booking dibatalkan.')
      await refreshBookings()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  function logout() {
    setToken('')
    setUser(null)
    setRooms([])
    setBookings([])
    setAvailability(null)
    setEditingId('')
    setBusy(false)
    setDashboardLoading(false)
    setNotice('')
    setError('')
  }

  if (!token) {
    return (
      <main className="auth-shell">
        <section className="auth-aside">
          <div className="brand-mark">CR</div>
          <p className="eyebrow">CAMPUS FACILITIES</p>
          <h1>Ruang untuk ide besar.</h1>
          <p className="aside-copy">
            Temukan ruang yang tepat, cek jadwalnya, dan atur reservasi kampus
            dalam satu tempat.
          </p>
          <div className="aside-note">
            <span className="status-dot" />
            Booking terhubung langsung ke layanan kampus
          </div>
        </section>

        <section className="auth-card">
          <p className="eyebrow">CAMPUS ROOM BOOKING</p>
          <h2>{authMode === 'login' ? 'Selamat datang' : 'Buat akun'}</h2>
          <p className="muted">
            {authMode === 'login'
              ? 'Masuk untuk melihat ruangan dan booking Anda.'
              : 'Daftarkan akun untuk mulai menggunakan layanan.'}
          </p>

          {error && <div className="alert alert-error" role="alert">{error}</div>}
          {notice && <div className="alert alert-success" role="status">{notice}</div>}

          <form className="stack-form" onSubmit={handleAuthSubmit}>
            {authMode === 'register' && (
              <label>
                Nama
                <input
                  required
                  minLength="2"
                  maxLength="100"
                  value={authForm.name}
                  onChange={(event) => setAuthForm({ ...authForm, name: event.target.value })}
                  autoComplete="name"
                />
              </label>
            )}
            <label>
              Email
              <input
                required
                type="email"
                value={authForm.email}
                onChange={(event) => setAuthForm({ ...authForm, email: event.target.value })}
                autoComplete="email"
              />
            </label>
            <label>
              Password
              <input
                required
                type="password"
                minLength="8"
                maxLength="72"
                value={authForm.password}
                onChange={(event) => setAuthForm({ ...authForm, password: event.target.value })}
                autoComplete={authMode === 'login' ? 'current-password' : 'new-password'}
              />
            </label>
            <button className="button button-primary button-wide" disabled={busy}>
              {busy ? 'Memproses...' : authMode === 'login' ? 'Masuk' : 'Daftar'}
            </button>
          </form>

          <button
            className="link-button"
            type="button"
            onClick={() => {
              setAuthMode(authMode === 'login' ? 'register' : 'login')
              setError('')
              setNotice('')
            }}
          >
            {authMode === 'login' ? 'Belum punya akun? Daftar' : 'Sudah punya akun? Masuk'}
          </button>
          <p className="security-note">Sesi disimpan di memori halaman dan tidak ditulis ke local storage.</p>
        </section>
      </main>
    )
  }

  const activeBookings = bookings.filter((booking) => booking.status !== 'cancelled')

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#dashboard" aria-label="Campus Rooms dashboard">
          <span className="brand-mark brand-mark-small">CR</span>
          <span>campus<span className="brand-light">rooms</span></span>
        </a>
        <div className="topbar-user">
          <div className="avatar">{(user?.name || user?.email || 'U').slice(0, 1).toUpperCase()}</div>
          <div className="user-copy">
            <strong>{user?.name || 'Pengguna'}</strong>
            <span>{user?.email}</span>
          </div>
          <button className="button button-quiet" type="button" onClick={logout}>Keluar</button>
        </div>
      </header>

      <section className="welcome-panel" id="dashboard">
        <div>
          <p className="eyebrow eyebrow-light">RUANG KAMPUS, LEBIH MUDAH</p>
          <h1>Rencanakan ruang<br />untuk hari produktif.</h1>
          <p className="welcome-copy">Cek ketersediaan sebelum membuat reservasi.</p>
        </div>
        <div className="welcome-stat">
          <span className="stat-number">{activeBookings.length.toString().padStart(2, '0')}</span>
          <span>booking aktif</span>
        </div>
        <div className="decor-orbit orbit-one" />
        <div className="decor-orbit orbit-two" />
      </section>

      {(error || notice) && (
        <div className={`alert page-alert ${error ? 'alert-error' : 'alert-success'}`} role={error ? 'alert' : 'status'}>
          {error || notice}
        </div>
      )}

      <section className="section-heading">
        <div>
          <p className="eyebrow">MULAI RESERVASI</p>
          <h2>Temukan waktu yang pas</h2>
        </div>
        <span className="section-caption">Availability tidak mengunci jadwal; booking tetap divalidasi saat dikirim.</span>
      </section>

      <section className="booking-layout">
        <section className="booking-card">
          <form onSubmit={handleAvailability}>
          <div className="card-heading">
            <span className="step-number">01</span>
            <div>
              <h3>Cek ketersediaan</h3>
              <p>Pilih ruangan dan waktu yang Anda butuhkan.</p>
            </div>
          </div>
          <label>
            Ruangan
            <select
              required
              value={bookingForm.room_id}
              onChange={(event) => {
                setBookingForm({ ...bookingForm, room_id: event.target.value })
                setAvailability(null)
              }}
            >
              {rooms.length === 0 && <option value="">Tidak ada ruangan aktif</option>}
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name} · {room.room_code}
                </option>
              ))}
            </select>
          </label>
          <div className="form-grid">
            <label>
              Tanggal
              <input
                required
                type="date"
                min={getDefaultDate()}
                value={bookingForm.booking_date}
                onChange={(event) => {
                  setBookingForm({ ...bookingForm, booking_date: event.target.value })
                  setAvailability(null)
                }}
              />
            </label>
            <label>
              Mulai
              <input
                required
                type="time"
                value={bookingForm.start_time}
                onChange={(event) => {
                  setBookingForm({ ...bookingForm, start_time: event.target.value })
                  setAvailability(null)
                }}
              />
            </label>
            <label>
              Selesai
              <input
                required
                type="time"
                value={bookingForm.end_time}
                onChange={(event) => {
                  setBookingForm({ ...bookingForm, end_time: event.target.value })
                  setAvailability(null)
                }}
              />
            </label>
          </div>
          <button className="button button-secondary button-wide" type="submit" disabled={busy || rooms.length === 0}>
            {busy ? 'Memeriksa...' : 'Cek jadwal'}
          </button>

          {availability !== null && (
            <div className={`availability-result ${availability ? 'is-available' : 'is-busy'}`} role="status">
              <span className="availability-icon">{availability ? '✓' : '!'}</span>
              <span>{availability ? 'Jadwal tersedia' : 'Jadwal sudah terisi'}</span>
            </div>
          )}
          </form>

          <div className="booking-divider" />
          <div className="card-heading card-heading-small">
            <span className="step-number">02</span>
            <div>
              <h3>Buat booking</h3>
              <p>Jadwal akan divalidasi kembali oleh layanan.</p>
            </div>
          </div>
          <form className="booking-create-form" onSubmit={handleBookingSubmit}>
            <label>
              Tujuan penggunaan
              <textarea
                required
                maxLength="255"
                rows="3"
                placeholder="Contoh: diskusi kelompok mata kuliah"
                value={bookingForm.purpose}
                onChange={(event) => setBookingForm({ ...bookingForm, purpose: event.target.value })}
              />
            </label>
            <button className="button button-primary button-wide" disabled={busy || availability !== true}>
              {busy ? 'Memproses...' : 'Buat reservasi'}
            </button>
          </form>
          {availability !== true && <p className="form-hint">Cek jadwal dan pastikan tersedia sebelum membuat reservasi.</p>}
        </section>

        <aside className="rooms-panel">
          <div className="panel-title">
            <div>
              <p className="eyebrow">PILIHAN RUANG</p>
              <h3>Ruangan aktif</h3>
            </div>
            <span className="count-pill">{rooms.length}</span>
          </div>
          {dashboardLoading ? (
            <div className="empty-state" role="status">Memuat daftar ruangan...</div>
          ) : rooms.length === 0 ? (
            <div className="empty-state">Belum ada ruangan aktif yang tersedia.</div>
          ) : (
            <div className="room-list">
              {rooms.map((room, index) => (
                <button
                  className={`room-card ${String(room.id) === bookingForm.room_id ? 'room-selected' : ''}`}
                  key={room.id}
                  type="button"
                  onClick={() => {
                    setBookingForm({ ...bookingForm, room_id: String(room.id) })
                    setAvailability(null)
                  }}
                >
                  <span className={`room-symbol room-symbol-${index % 3}`}>{room.room_code?.slice(0, 2) || 'R'}</span>
                  <span className="room-details">
                    <strong>{room.name}</strong>
                    <span>{room.location || 'Lokasi belum diatur'}</span>
                    <small>Kapasitas {room.capacity} orang</small>
                  </span>
                  <span className="room-arrow">↗</span>
                </button>
              ))}
            </div>
          )}
          <div className="rooms-footnote">
            <span className="status-dot" />
            Hanya ruangan aktif yang ditampilkan
          </div>
        </aside>
      </section>

      <section className="section-heading history-heading">
        <div>
          <p className="eyebrow">AKTIVITAS ANDA</p>
          <h2>Riwayat booking</h2>
        </div>
        <button className="button button-quiet" type="button" onClick={refreshBookings} disabled={busy}>
          Segarkan
        </button>
      </section>

      <section className="booking-list" aria-live="polite">
        {dashboardLoading ? (
          <div className="empty-state" role="status">Memuat riwayat booking...</div>
        ) : bookings.length === 0 ? (
          <div className="empty-state">Belum ada booking. Reservasi Anda akan muncul di sini.</div>
        ) : (
          bookings.map((booking) => {
            const room = rooms.find((item) => Number(item.id) === Number(booking.room_id))
            const canEdit = booking.status === 'pending'
            const canCancel = ['pending', 'confirmed'].includes(booking.status)
            return (
              <article className={`booking-row ${booking.status === 'cancelled' ? 'booking-cancelled' : ''}`} key={booking.id}>
                <div className="booking-date-tile">
                  <span>{new Date(`${booking.booking_date}T00:00:00`).toLocaleDateString('id-ID', { day: '2-digit' })}</span>
                  <small>{new Date(`${booking.booking_date}T00:00:00`).toLocaleDateString('id-ID', { month: 'short' })}</small>
                </div>
                <div className="booking-main">
                  <div className="booking-title-row">
                    <h3>{room?.name || `Ruangan ${booking.room_id}`}</h3>
                    <span className={`status-badge status-${booking.status}`}>{booking.status}</span>
                  </div>
                  <p>{booking.purpose}</p>
                  <span className="booking-meta">
                    {booking.booking_date} · {formatTime(booking.start_time)}–{formatTime(booking.end_time)}
                  </span>
                </div>
                <div className="booking-actions">
                  {editingId === booking.id ? (
                    <form className="edit-form" onSubmit={(event) => handleUpdate(event, booking.id)}>
                      <input
                        aria-label="Tujuan booking baru"
                        required
                        maxLength="255"
                        value={purposeDraft}
                        onChange={(event) => setPurposeDraft(event.target.value)}
                      />
                      <button className="button button-primary button-small" disabled={busy}>Simpan</button>
                      <button className="button button-quiet button-small" type="button" onClick={() => setEditingId('')}>Batal</button>
                    </form>
                  ) : (
                    <>
                      {canEdit && (
                        <button
                          className="button button-quiet button-small"
                          type="button"
                          onClick={() => {
                            setEditingId(booking.id)
                            setPurposeDraft(booking.purpose)
                          }}
                        >
                          Ubah
                        </button>
                      )}
                      {canCancel && (
                        <button
                          className="button button-danger button-small"
                          type="button"
                          disabled={busy}
                          onClick={() => handleCancel(booking.id)}
                        >
                          Batalkan
                        </button>
                      )}
                    </>
                  )}
                </div>
              </article>
            )
          })
        )}
      </section>

      <footer className="page-footer">
        <span>Campus Rooms</span>
        <span>Microservices · API Gateway · RabbitMQ</span>
      </footer>
    </main>
  )
}

export default App
