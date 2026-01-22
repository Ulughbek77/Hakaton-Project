import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface DemoPost {
  id: string;
  author_handle: string;
  caption_text: string;
  image_url: string;
  created_at: string;
}

export interface DetectedKeyword {
  word: string;
  category: string;
  evidence: string;
}

export interface CodeWord {
  term: string;
  likely_meaning: string;
  confidence: string;
}

export interface AnalysisResult {
  id: string;
  post_id?: string;
  classification: string;
  risk_score: number;
  confidence_score: number;
  detected_keywords: DetectedKeyword[];
  code_words: CodeWord[];
  suspicious_patterns: string[];
  explanation: string;
  recommendations: string;
  analyzed_at: string;
}

export interface BatchAnalysisProgress {
  current: number;
  total: number;
  status: string;
  results: AnalysisResult[];
}

export const authAPI = {
  login: async (username: string, password: string) => {
    const response = await api.post('/api/auth/login', { username, password });
    return response.data;
  },
};

export const postsAPI = {
  getAll: async (): Promise<DemoPost[]> => {
    const response = await api.get('/api/demo/posts');
    return response.data;
  },
  
  getById: async (id: string): Promise<DemoPost> => {
    const response = await api.get(`/api/demo/posts/${id}`);
    return response.data;
  },
};

export const analysisAPI = {
  analyzeSingle: async (postId: string): Promise<AnalysisResult> => {
    const response = await api.post('/api/analyze', { post_id: postId });
    return response.data;
  },
  
  analyzeBatch: async (postIds?: string[]): Promise<BatchAnalysisProgress> => {
    const response = await api.post('/api/analyze/batch', { 
      post_ids: postIds 
    });
    return response.data;
  },
  
  getHistory: async (minRisk: number = 0): Promise<any[]> => {
    const response = await api.get(`/api/messages?min_risk=${minRisk}`);
    return response.data;
  },
};

export const statsAPI = {
  get: async () => {
    const response = await api.get('/api/stats');
    return response.data;
  },
};

export default api;