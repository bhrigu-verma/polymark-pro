import { useState } from 'react'
import './App.css'

function App() {
  const [activeTab, setActiveTab] = useState('dashboard')

  const renderContent = () => {
    switch(activeTab) {
      case 'dashboard': return <Dashboard />
      case 'vacuum': return <VacuumScanner />
      case 'arbitrage': return <ArbitragePanel />
      case 'game': return <Leaderboard />
      default: return <Dashboard />
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="logo">Liquidity Vacuum Detector</div>
        <nav className="nav">
          <button className={activeTab === 'dashboard' ? 'active' : ''} onClick={() => setActiveTab('dashboard')}>Dashboard</button>
          <button className={activeTab === 'vacuum' ? 'active' : ''} onClick={() => setActiveTab('vacuum')}>Vacuum Scanner</button>
          <button className={activeTab === 'arbitrage' ? 'active' : ''} onClick={() => setActiveTab('arbitrage')}>Arbitrage</button>
          <button className={activeTab === 'game' ? 'active' : ''} onClick={() => setActiveTab('game')}>Leaderboard</button>
        </nav>
      </header>
      <main className="main">
        {renderContent()}
      </main>
    </div>
  )
}

function Dashboard() {
  const [stats] = useState({
    activeVacuums: 12,
    opportunities: 5,
    activeHunters: 48,
    arbOpportunities: 2
  })

  return (
    <div className="dashboard">
      <h1>Dashboard</h1>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{stats.activeVacuums}</div>
          <div className="stat-label">Active Vacuums</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.opportunities}</div>
          <div className="stat-label">High Score Opportunities</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.activeHunters}</div>
          <div className="stat-label">Active Hunters</div>
        </div>
        <div className="stat-card highlight">
          <div className="stat-value">{stats.arbOpportunities}</div>
          <div className="stat-label">Arb Opportunities</div>
        </div>
      </div>
      <div className="section">
        <h2>System Status</h2>
        <div className="status-grid">
          <div className="status-item">
            <span className="status-dot active"></span>
            <span>Vacuum Detector: Active</span>
          </div>
          <div className="status-item">
            <span className="status-dot active"></span>
            <span>AI Predictor: Active</span>
          </div>
          <div className="status-item">
            <span className="status-dot active"></span>
            <span>Toxicity Shield: Active</span>
          </div>
          <div className="status-item">
            <span className="status-dot active"></span>
            <span>Cross-Chain Scanner: Active</span>
          </div>
        </div>
      </div>
    </div>
  )
}

function VacuumScanner() {
  const [vacuums, setVacuums] = useState([])
  const [loading, setLoading] = useState(false)
  const [testResult, setTestResult] = useState(null)

  const scanMarkets = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/vacuum/markets')
      const data = await res.json()
      setVacuums(data.vacuums || [])
    } catch (e) {
      console.error(e)
    }
    setLoading(false)
  }

  const testDetection = async () => {
    try {
      const res = await fetch('/api/vacuum/detect', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          market_id: "test-1",
          question: "Will BTC reach $100K?",
          yes_price: 0.45,
          no_price: 0.55
        })
      })
      const data = await res.json()
      setTestResult(data)
    } catch (e) {
      setTestResult({error: "API not running"})
    }
  }

  return (
    <div className="scanner">
      <h1>Vacuum Scanner</h1>
      <div className="actions">
        <button onClick={scanMarkets} disabled={loading} className="btn-primary">
          {loading ? 'Scanning...' : 'Scan Markets'}
        </button>
        <button onClick={testDetection} className="btn-secondary">
          Test Detection
        </button>
      </div>

      {testResult && (
        <div className="result-box">
          <h3>Detection Result</h3>
          {testResult.error ? (
            <p className="error">{testResult.error}</p>
          ) : (
            <div className="result-grid">
              <div>Spread: {(testResult.spread * 100).toFixed(1)}%</div>
              <div>Severity: {testResult.severity}</div>
              <div>Score: {testResult.opportunity_score.toFixed(1)}</div>
              <div>Mid Price: ${testResult.mid_price.toFixed(2)}</div>
            </div>
          )}
        </div>
      )}

      <div className="vacuums-list">
        <h2>Detected Vacuums ({vacuums.length})</h2>
        {vacuums.length === 0 ? (
          <p className="empty">No vacuums detected. Click Scan Markets to search.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Market</th>
                <th>Yes</th>
                <th>No</th>
                <th>Spread</th>
                <th>Severity</th>
                <th>Score</th>
              </tr>
            </thead>
            <tbody>
              {vacuums.map((v, i) => (
                <tr key={i}>
                  <td>{v.question?.substring(0, 40)}...</td>
                  <td>{v.yes_price?.toFixed(2)}</td>
                  <td>{v.no_price?.toFixed(2)}</td>
                  <td>{(v.spread * 100).toFixed(1)}%</td>
                  <td><span className={`badge ${v.severity}`}>{v.severity}</span></td>
                  <td>{v.score?.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

function ArbitragePanel() {
  const [opportunities, setOpportunities] = useState([])
  const [quotes, setQuotes] = useState([])
  const [loading, setLoading] = useState(false)

  const fetchOpportunities = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/vacuum/arbitrage/opportunities')
      const data = await res.json()
      setOpportunities(data.opportunities || [])
    } catch (e) {
      console.error(e)
    }
    setLoading(false)
  }

  const fetchQuotes = async () => {
    try {
      const res = await fetch('/api/vacuum/arbitrage/quotes')
      const data = await res.json()
      setQuotes(data.quotes || [])
    } catch (e) {
      console.error(e)
    }
  }

  return (
    <div className="arbitrage">
      <h1>Cross-Chain Arbitrage</h1>
      <div className="actions">
        <button onClick={fetchOpportunities} disabled={loading} className="btn-primary">
          {loading ? 'Finding...' : 'Find Opportunities'}
        </button>
        <button onClick={fetchQuotes} className="btn-secondary">
          Refresh Quotes
        </button>
      </div>

      <div className="quotes-section">
        <h2>Chain Quotes</h2>
        {quotes.length === 0 ? (
          <p className="empty">Click Refresh Quotes to load data</p>
        ) : (
          <div className="quotes-grid">
            {quotes.map((q, i) => (
              <div key={i} className="quote-card">
                <div className="quote-chain">{q.chain}</div>
                <div className="quote-price">Yes: ${q.price_yes.toFixed(2)} | No: ${q.price_no.toFixed(2)}</div>
                <div className="quote-meta">Gas: ${q.gas_cost} | Bridge: {q.bridge_time_min}min</div>
                <div className="quote-spread">Spread: {(q.spread * 100).toFixed(1)}%</div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="opportunities-section">
        <h2>Opportunities ({opportunities.length})</h2>
        {opportunities.length === 0 ? (
          <p className="empty">Click Find Opportunities to search</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Buy Chain</th>
                <th>Sell Chain</th>
                <th>Buy Price</th>
                <th>Sell Price</th>
                <th>Net Profit</th>
                <th>ROI</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {opportunities.map((opp, i) => (
                <tr key={i}>
                  <td>{opp.buy_chain}</td>
                  <td>{opp.sell_chain}</td>
                  <td>${opp.buy_price.toFixed(2)}</td>
                  <td>${opp.sell_price.toFixed(2)}</td>
                  <td className="profit">${opp.net_profit.toFixed(2)}</td>
                  <td>{opp.roi_percent.toFixed(2)}%</td>
                  <td><span className={`badge ${opp.confidence}`}>{opp.confidence}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

function Leaderboard() {
  const [leaderboard, setLeaderboard] = useState([])
  const [loading, setLoading] = useState(false)
  const [registerData, setRegisterData] = useState({ user_id: '', username: '' })
  const [userStats, setUserStats] = useState(null)

  const fetchLeaderboard = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/vacuum/game/leaderboard')
      const data = await res.json()
      setLeaderboard(data.leaderboard || [])
    } catch (e) {
      console.error(e)
    }
    setLoading(false)
  }

  const register = async () => {
    if (!registerData.user_id || !registerData.username) return
    try {
      await fetch('/api/vacuum/game/register', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(registerData)
      })
      fetchLeaderboard()
    } catch (e) {
      console.error(e)
    }
  }

  const getStats = async () => {
    if (!registerData.user_id) return
    try {
      const res = await fetch(`/api/vacuum/game/stats/${registerData.user_id}`)
      const data = await res.json()
      setUserStats(data)
    } catch (e) {
      console.error(e)
    }
  }

  return (
    <div className="leaderboard-page">
      <h1>Vacuum Hunter Game</h1>

      <div className="register-section">
        <h2>Join the Hunt</h2>
        <div className="register-form">
          <input
            type="text"
            placeholder="User ID"
            value={registerData.user_id}
            onChange={e => setRegisterData({...registerData, user_id: e.target.value})}
          />
          <input
            type="text"
            placeholder="Username"
            value={registerData.username}
            onChange={e => setRegisterData({...registerData, username: e.target.value})}
          />
          <button onClick={register} className="btn-primary">Register</button>
          <button onClick={getStats} className="btn-secondary">My Stats</button>
        </div>
      </div>

      {userStats && (
        <div className="user-stats">
          <h3>Your Stats</h3>
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-value">{userStats.points}</div>
              <div className="stat-label">Points</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">#{userStats.rank}</div>
              <div className="stat-label">Rank</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{userStats.streak}</div>
              <div className="stat-label">Streak</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{userStats.vacuums_filled}</div>
              <div className="stat-label">Filled</div>
            </div>
          </div>
          {userStats.badges?.length > 0 && (
            <div className="badges">
              <h4>Badges: {userStats.badges.join(', ')}</h4>
            </div>
          )}
        </div>
      )}

      <div className="leaderboard-section">
        <div className="leaderboard-header">
          <h2>Leaderboard</h2>
          <button onClick={fetchLeaderboard} disabled={loading} className="btn-secondary">
            {loading ? 'Loading...' : 'Refresh'}
          </button>
        </div>
        {leaderboard.length === 0 ? (
          <p className="empty">No hunters yet. Register to start!</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Rank</th>
                <th>Username</th>
                <th>Points</th>
                <th>Streak</th>
                <th>Filled</th>
                <th>Badges</th>
              </tr>
            </thead>
            <tbody>
              {leaderboard.map((h, i) => (
                <tr key={i}>
                  <td>#{h.rank}</td>
                  <td>{h.username}</td>
                  <td>{h.points}</td>
                  <td>{h.streak}</td>
                  <td>{h.vacuums_filled}</td>
                  <td>{h.badges?.join(', ') || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export default App
