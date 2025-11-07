'use client';

import { useState } from 'react';

interface AgentResponse {
  agent_name: string;
  perspective: string;
  recommendation: string;
  weight: number;
  reasoning: string;
}

interface DecisionResult {
  request_id: string;
  user_input: string;
  agent_responses: AgentResponse[];
  final_decision: string;
  reasoning: string;
  paei_weights: { [key: string]: number };
  latency_ms: number;
}

export default function Home() {
  const [input, setInput] = useState('');
  const [result, setResult] = useState<DecisionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [recoveryScore, setRecoveryScore] = useState(35);
  const [workDays, setWorkDays] = useState(6);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    if (!input.trim()) {
      setError('Please enter a question');
      return;
    }

    setLoading(true);
    setError('');
    
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';
      
      const response = await fetch(`${apiBase}/ai/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_input: input,
          context: {
            recovery_score: recoveryScore,
            consecutive_work_days: workDays,
            weather: 'clear'
          }
        })
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get decision');
      console.error('Error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-5xl mx-auto">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            POS Decision Engine
          </h1>
          <p className="text-gray-600">
            Multi-Agent AI System with PAEI Framework
          </p>
        </div>

        {/* Input Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Your Question
            </label>
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="e.g., 'Should I take this afternoon off?'"
              rows={3}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          </div>

          {/* Context Controls */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Recovery Score: {recoveryScore}%
              </label>
              <input
                type="range"
                min="0"
                max="100"
                value={recoveryScore}
                onChange={(e) => setRecoveryScore(parseInt(e.target.value))}
                className="w-full"
              />
              <div className="flex justify-between text-xs text-gray-500">
                <span>Low</span>
                <span>High</span>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Consecutive Work Days: {workDays}
              </label>
              <input
                type="range"
                min="1"
                max="14"
                value={workDays}
                onChange={(e) => setWorkDays(parseInt(e.target.value))}
                className="w-full"
              />
              <div className="flex justify-between text-xs text-gray-500">
                <span>1</span>
                <span>14</span>
              </div>
            </div>
          </div>

          <button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full bg-indigo-600 text-white py-3 px-6 rounded-lg font-semibold hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Processing...' : 'Get AI Decision'}
          </button>

          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
              {error}
            </div>
          )}
        </div>

        {/* Results Section */}
        {result && (
          <div className="space-y-6">
            {/* Agent Responses */}
            <div className="bg-white rounded-lg shadow-lg p-6">
              <h2 className="text-2xl font-bold text-gray-800 mb-4">
                Multi-Agent Analysis
              </h2>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {result.agent_responses.map((agent, idx) => (
                  <div
                    key={idx}
                    className="border-2 border-gray-200 rounded-lg p-4 hover:border-indigo-300 transition-colors"
                  >
                    <div className="flex justify-between items-start mb-2">
                      <h3 className="font-semibold text-lg text-gray-800">
                        {agent.agent_name}
                      </h3>
                      <span className="text-xs bg-indigo-100 text-indigo-800 px-2 py-1 rounded">
                        {agent.perspective}
                      </span>
                    </div>
                    
                    <p className="text-gray-700 mb-2 text-sm">
                      {agent.recommendation}
                    </p>
                    
                    <p className="text-gray-500 text-xs mb-2">
                      {agent.reasoning}
                    </p>
                    
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-gray-600">Weight:</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-indigo-500 h-2 rounded-full"
                          style={{ width: `${(agent.weight / 2) * 100}%` }}
                        />
                      </div>
                      <span className="text-xs font-medium">{agent.weight.toFixed(1)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Final Decision */}
            <div className="bg-gradient-to-r from-indigo-500 to-purple-600 rounded-lg shadow-lg p-6 text-white">
              <h2 className="text-2xl font-bold mb-4">Final Decision</h2>
              
              <div className="bg-white/10 rounded-lg p-4 mb-4">
                <p className="text-xl font-semibold mb-2">
                  {result.final_decision}
                </p>
                <p className="text-sm opacity-90">
                  {result.reasoning}
                </p>
              </div>

              {/* PAEI Weights Visualization */}
              <div className="grid grid-cols-4 gap-2 mb-4">
                {Object.entries(result.paei_weights).map(([key, value]) => (
                  <div key={key} className="text-center">
                    <div className="text-2xl font-bold">{value.toFixed(1)}</div>
                    <div className="text-xs opacity-75">{key}</div>
                  </div>
                ))}
              </div>

              <div className="flex justify-between text-sm opacity-75">
                <span>Request ID: {result.request_id.slice(0, 8)}...</span>
                <span>Processed in {result.latency_ms}ms</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
