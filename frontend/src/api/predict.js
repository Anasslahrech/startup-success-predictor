import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

export async function predictSuccess(payload) {
  const response = await axios.post(`${API_BASE_URL}/predict`, payload)
  return response.data
}
