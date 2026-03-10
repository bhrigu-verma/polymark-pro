const API_BASE = 'http://localhost:8000/api';

export const api = {
  // Vacuum Detection
  detectVacuum: async (data) => {
    const res = await fetch(`${API_BASE}/vacuum/detect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return res.json();
  },

  scanMarkets: async (limit = 50) => {
    const res = await fetch(`${API_BASE}/vacuum/markets?limit=${limit}`);
    return res.json();
  },

  // AI Predictor
  updateVolume: async (volume) => {
    const res = await fetch(`${API_BASE}/vacuum/predictor/volume`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ volume }),
    });
    return res.json();
  },

  getPrediction: async (horizon = 15) => {
    const res = await fetch(`${API_BASE}/vacuum/predictor/predict?horizon=${horizon}`);
    return res.json();
  },

  getPredictorStats: async () => {
    const res = await fetch(`${API_BASE}/vacuum/predictor/stats`);
    return res.json();
  },

  // Toxicity Shield
  analyzeToxicity: async (data) => {
    const res = await fetch(`${API_BASE}/vacuum/toxicity/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return res.json();
  },

  // Game
  registerHunter: async (userId, username) => {
    const res = await fetch(`${API_BASE}/vacuum/game/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, username }),
    });
    return res.json();
  },

  recordFill: async (userId, isConsecutive = false) => {
    const res = await fetch(`${API_BASE}/vacuum/game/fill`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, is_consecutive: isConsecutive }),
    });
    return res.json();
  },

  getLeaderboard: async (limit = 10) => {
    const res = await fetch(`${API_BASE}/vacuum/game/leaderboard?limit=${limit}`);
    return res.json();
  },

  getUserStats: async (userId) => {
    const res = await fetch(`${API_BASE}/vacuum/game/stats/${userId}`);
    return res.json();
  },

  // Arbitrage
  getArbitrageOpportunities: async (size = 100) => {
    const res = await fetch(`${API_BASE}/vacuum/arbitrage/opportunities?size=${size}`);
    return res.json();
  },

  getBestArbitrage: async (size = 100) => {
    const res = await fetch(`${API_BASE}/vacuum/arbitrage/best?size=${size}`);
    return res.json();
  },

  getChainQuotes: async () => {
    const res = await fetch(`${API_BASE}/vacuum/arbitrage/quotes`);
    return res.json();
  },
};
