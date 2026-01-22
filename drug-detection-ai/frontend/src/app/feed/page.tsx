'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Shield, Play, History, TrendingUp, AlertCircle } from 'lucide-react';
import { postsAPI, analysisAPI, DemoPost, AnalysisResult } from '@/lib/api';

export default function FeedPage() {
  const router = useRouter();
  const [posts, setPosts] = useState<DemoPost[]>([]);
  const [results, setResults] = useState<Map<string, AnalysisResult>>(new Map());
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState({ current: 0, total: 0 });
  const [activeTab, setActiveTab] = useState<'feed' | 'history'>('feed');

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      router.push('/');
      return;
    }
    loadPosts();
  }, []);

  const loadPosts = async () => {
    try {
      const data = await postsAPI.getAll();
      setPosts(data);
    } catch (error) {
      console.error('Failed to load posts:', error);
      alert('Failed to load posts. Please login again.');
      router.push('/');
    }
  };

  const handleBatchAnalyze = async () => {
    if (analyzing) return;
    
    setAnalyzing(true);
    setProgress({ current: 0, total: posts.length });
    setResults(new Map());

    try {
      const response = await analysisAPI.analyzeBatch();
      
      const newResults = new Map<string, AnalysisResult>();
      response.results.forEach((result) => {
        if (result.post_id) {
          newResults.set(result.post_id, result);
        }
      });
      
      setResults(newResults);
      setProgress({ current: response.results.length, total: posts.length });
      alert(`Analysis complete! Analyzed ${response.results.length} posts.`);
    } catch (error) {
      console.error('Batch analysis failed:', error);
      alert('Analysis failed. Please try again.');
    } finally {
      setAnalyzing(false);
    }
  };

  const getRiskColor = (score: number) => {
    if (score >= 80) return 'border-red-500 bg-red-900/20';
    if (score >= 60) return 'border-orange-500 bg-orange-900/20';
    if (score >= 40) return 'border-yellow-500 bg-yellow-900/20';
    return 'border-green-500 bg-green-900/20';
  };

  const getRiskLabel = (score: number) => {
    if (score >= 80) return 'CRITICAL';
    if (score >= 60) return 'HIGH RISK';
    if (score >= 40) return 'MODERATE';
    if (score >= 20) return 'LOW';
    return 'SAFE';
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    router.push('/');
  };

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Header */}
      <header className="bg-slate-800 border-b border-slate-700 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Shield className="w-8 h-8 text-blue-400" />
              <div>
                <h1 className="text-xl font-bold text-white">Drug Detection AI</h1>
                <p className="text-xs text-slate-400">Instagram Feed Analysis</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              {analyzing && (
                <div className="flex items-center space-x-2 px-4 py-2 bg-blue-900/30 border border-blue-700 rounded-lg">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-400"></div>
                  <span className="text-sm text-blue-300">
                    Analyzing {progress.current}/{progress.total}
                  </span>
                </div>
              )}
              <button
                onClick={handleLogout}
                className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Action Bar */}
      <div className="bg-slate-800 border-b border-slate-700">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex space-x-2">
              <button
                onClick={() => setActiveTab('feed')}
                className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                  activeTab === 'feed'
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-400 hover:text-white hover:bg-slate-700'
                }`}
              >
                Feed ({posts.length})
              </button>
              <button
                onClick={() => setActiveTab('history')}
                className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                  activeTab === 'history'
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-400 hover:text-white hover:bg-slate-700'
                }`}
              >
                <History className="inline w-4 h-4 mr-2" />
                History
              </button>
            </div>
            
            {activeTab === 'feed' && (
              <button
                onClick={handleBatchAnalyze}
                disabled={analyzing || posts.length === 0}
                className="flex items-center space-x-2 px-6 py-3 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-700 hover:to-blue-600 disabled:from-slate-700 disabled:to-slate-700 text-white font-semibold rounded-lg transition-all disabled:cursor-not-allowed shadow-lg"
              >
                <Play className="w-5 h-5" />
                <span>Analyze All {posts.length} Posts</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {activeTab === 'feed' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {posts.map((post) => {
              const result = results.get(post.id);
              return (
                <div
                  key={post.id}
                  className={`bg-slate-800 rounded-xl overflow-hidden border-2 transition-all ${
                    result ? getRiskColor(result.risk_score) : 'border-slate-700'
                  }`}
                >
                  {/* Post Image */}
                  <div className="aspect-square bg-slate-900 flex items-center justify-center">
                    <img
                      src={post.image_url || '/api/placeholder/400/400'}
                      alt="Post"
                      className="w-full h-full object-cover"
                    />
                  </div>

                  {/* Post Content */}
                  <div className="p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{post.author_handle}</span>
                      {result && (
                        <span className={`px-2 py-1 text-xs font-bold rounded ${
                          result.risk_score >= 80 ? 'bg-red-600 text-white' :
                          result.risk_score >= 60 ? 'bg-orange-600 text-white' :
                          result.risk_score >= 40 ? 'bg-yellow-600 text-black' :
                          'bg-green-600 text-white'
                        }`}>
                          {result.risk_score}
                        </span>
                      )}
                    </div>

                    <p className="text-sm text-slate-300 line-clamp-3">{post.caption_text}</p>

                    {result && (
                      <div className="pt-3 border-t border-slate-700 space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold text-slate-400">CLASSIFICATION</span>
                          <span className="text-xs font-bold text-white uppercase">
                            {result.classification.replace('_', ' ')}
                          </span>
                        </div>

                        {result.detected_keywords.length > 0 && (
                          <div>
                            <span className="text-xs font-semibold text-red-400 block mb-1">
                              DETECTED KEYWORDS
                            </span>
                            <div className="flex flex-wrap gap-1">
                              {result.detected_keywords.slice(0, 3).map((kw, idx) => (
                                <span
                                  key={idx}
                                  className="px-2 py-1 bg-red-900/40 text-red-300 text-xs rounded border border-red-800"
                                >
                                  {kw.word}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        {result.suspicious_patterns.length > 0 && (
                          <div>
                            <span className="text-xs font-semibold text-orange-400 block mb-1">
                              PATTERNS
                            </span>
                            <div className="flex flex-wrap gap-1">
                              {result.suspicious_patterns.slice(0, 3).map((pattern, idx) => (
                                <span
                                  key={idx}
                                  className="px-2 py-1 bg-orange-900/40 text-orange-300 text-xs rounded"
                                >
                                  {pattern}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        <div className="pt-2">
                          <p className="text-xs text-slate-400 line-clamp-2">
                            {result.explanation}
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-12 text-slate-400">
            <History className="w-16 h-16 mx-auto mb-4 opacity-50" />
            <p>Analysis history will appear here</p>
          </div>
        )}
      </main>
    </div>
  );
}