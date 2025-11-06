import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  TrendingUp, TrendingDown, AlertTriangle, Shield, Activity,
  BarChart3, PieChart, Target, Zap, Award, ArrowUp, ArrowDown,
  Calendar, RefreshCw
} from 'lucide-react';
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Cell
} from 'recharts';
import { riskAPI } from '../lib/api';
import toast from 'react-hot-toast';

const RiskGauge = ({ score, label }) => {
  const getColor = (score) => {
    if (score < 33) return '#10b981'; // Green
    if (score < 66) return '#f59e0b'; // Orange
    return '#ef4444'; // Red
  };

  const getLabel = (score) => {
    if (score < 33) return 'Low Risk';
    if (score < 66) return 'Medium Risk';
    return 'High Risk';
  };

  const circumference = 2 * Math.PI * 70;
  const strokeDashoffset = circumference - (score / 100) * circumference;
  const color = getColor(score);

  return (
    <div className="relative w-48 h-48 mx-auto">
      <svg className="transform -rotate-90" width="192" height="192">
        {/* Background circle */}
        <circle
          cx="96"
          cy="96"
          r="70"
          stroke="#e5e7eb"
          strokeWidth="12"
          fill="none"
        />
        {/* Progress circle */}
        <circle
          cx="96"
          cy="96"
          r="70"
          stroke={color}
          strokeWidth="12"
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
          className="transition-all duration-1000 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold" style={{ color }}>
          {score.toFixed(1)}
        </span>
        <span className="text-sm text-gray-600 mt-1">{getLabel(score)}</span>
      </div>
    </div>
  );
};

const FeatureCard = ({ icon: Icon, name, value, change, category }) => {
  const isPositive = change >= 0;
  
  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      className="card p-4"
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3 flex-1">
          <div className="p-2 bg-blue-50 rounded-lg">
            <Icon className="w-5 h-5 text-blue-600" />
          </div>
          <div className="flex-1">
            <p className="text-xs text-gray-500">{category}</p>
            <p className="text-sm font-semibold text-gray-900 mt-0.5">{name}</p>
            <p className="text-lg font-bold text-gray-900 mt-1">{value}</p>
          </div>
        </div>
        {change !== undefined && (
          <div className={`flex items-center gap-1 text-sm ${isPositive ? 'text-green-600' : 'text-red-600'}`}>
            {isPositive ? <ArrowUp className="w-4 h-4" /> : <ArrowDown className="w-4 h-4" />}
            <span className="font-semibold">{Math.abs(change).toFixed(1)}%</span>
          </div>
        )}
      </div>
    </motion.div>
  );
};

const RiskAnalysisDashboard = ({ portfolioId }) => {
  const [loading, setLoading] = useState(true);
  const [dashboardData, setDashboardData] = useState(null);
  const [selectedPeriod, setSelectedPeriod] = useState('3m');

  useEffect(() => {
    fetchDashboardData();
  }, [portfolioId]);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const response = await riskAPI.getDashboard();
      setDashboardData(response.data);
    } catch (error) {
      toast.error('Failed to load risk dashboard');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="spinner mb-4" />
          <p className="text-gray-600">Loading risk analysis...</p>
        </div>
      </div>
    );
  }

  if (!dashboardData || !dashboardData.current_prediction) {
    return (
      <div className="card">
        <div className="text-center py-12">
          <AlertTriangle className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">No Risk Analysis Available</h3>
          <p className="text-gray-600 mb-6">Upload transactions and run risk analysis to see insights</p>
          <button className="btn btn-primary">
            Analyze Risk
          </button>
        </div>
      </div>
    );
  }

  const {
    current_prediction,
    current_features,
    risk_trend,
    transaction_summary
  } = dashboardData;

  // Prepare data for charts
  const trendData = risk_trend?.map(item => ({
    date: new Date(item.prediction_date).toLocaleDateString(),
    score: parseFloat(item.predicted_risk_score),
    confidence: parseFloat(item.confidence_score) * 100
  })) || [];

  // Feature importance data
  const featureImportanceData = current_prediction.feature_importance
    ? Object.entries(current_prediction.feature_importance)
        .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
        .slice(0, 10)
        .map(([name, value]) => ({
          name: name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
          value: parseFloat(value),
          absValue: Math.abs(parseFloat(value))
        }))
    : [];

  // Behavioral radar data
  const behavioralData = [
    {
      category: 'Overtrading',
      value: (current_features?.overtrading_score || 0) * 100,
      fullMark: 100
    },
    {
      category: 'Panic Selling',
      value: (current_features?.panic_selling_score || 0) * 100,
      fullMark: 100
    },
    {
      category: 'FOMO Buying',
      value: (current_features?.fomo_buying_score || 0) * 100,
      fullMark: 100
    },
    {
      category: 'Market Timing',
      value: Math.abs((current_features?.market_timing_score || 0)) * 100,
      fullMark: 100
    }
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">Risk Analysis Dashboard</h2>
          <p className="text-gray-600 mt-1">AI-powered portfolio risk assessment</p>
        </div>
        <button
          onClick={fetchDashboardData}
          className="btn btn-secondary flex items-center gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Risk Score & Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Gauge */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="card lg:col-span-1"
        >
          <div className="text-center mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Current Risk Score</h3>
            <p className="text-sm text-gray-500">Based on 43 behavioral features</p>
          </div>
          <RiskGauge score={parseFloat(current_prediction.predicted_risk_score)} />
          <div className="mt-6 flex items-center justify-center gap-2">
            <div className={`px-4 py-2 rounded-full text-sm font-semibold ${
              current_prediction.predicted_risk_label === 'Low' ? 'bg-green-100 text-green-700' :
              current_prediction.predicted_risk_label === 'Medium' ? 'bg-orange-100 text-orange-700' :
              'bg-red-100 text-red-700'
            }`}>
              {current_prediction.predicted_risk_label} Risk
            </div>
            <div className="text-sm text-gray-500">
              {(parseFloat(current_prediction.confidence_score) * 100).toFixed(1)}% confidence
            </div>
          </div>
        </motion.div>

        {/* Key Metrics */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="card lg:col-span-2"
        >
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Key Risk Metrics</h3>
          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Activity className="w-5 h-5 text-blue-600" />
                <span className="text-sm text-blue-900 font-semibold">Volatility</span>
              </div>
              <p className="text-2xl font-bold text-blue-900">
                {((current_features?.portfolio_volatility || 0) * 100).toFixed(2)}%
              </p>
            </div>

            <div className="p-4 bg-gradient-to-br from-green-50 to-green-100 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Award className="w-5 h-5 text-green-600" />
                <span className="text-sm text-green-900 font-semibold">Sharpe Ratio</span>
              </div>
              <p className="text-2xl font-bold text-green-900">
                {(current_features?.sharpe_ratio || 0).toFixed(2)}
              </p>
            </div>

            <div className="p-4 bg-gradient-to-br from-orange-50 to-orange-100 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <TrendingDown className="w-5 h-5 text-orange-600" />
                <span className="text-sm text-orange-900 font-semibold">Max Drawdown</span>
              </div>
              <p className="text-2xl font-bold text-orange-900">
                {((current_features?.max_drawdown || 0) * 100).toFixed(2)}%
              </p>
            </div>

            <div className="p-4 bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Target className="w-5 h-5 text-purple-600" />
                <span className="text-sm text-purple-900 font-semibold">Turnover Ratio</span>
              </div>
              <p className="text-2xl font-bold text-purple-900">
                {(current_features?.turnover_ratio || 0).toFixed(2)}
              </p>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Risk Factors & Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Factors */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="card"
        >
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5 text-orange-500" />
            <h3 className="text-lg font-semibold text-gray-900">Risk Factors</h3>
          </div>
          <ul className="space-y-3">
            {current_prediction.risk_factors?.map((factor, index) => (
              <li key={index} className="flex items-start gap-3 p-3 bg-orange-50 rounded-lg">
                <div className="w-6 h-6 rounded-full bg-orange-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <span className="text-xs font-bold text-orange-600">{index + 1}</span>
                </div>
                <p className="text-sm text-orange-900">{factor}</p>
              </li>
            ))}
            {(!current_prediction.risk_factors || current_prediction.risk_factors.length === 0) && (
              <li className="text-sm text-gray-500 italic">No major risk factors detected</li>
            )}
          </ul>
        </motion.div>

        {/* Recommendations */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="card"
        >
          <div className="flex items-center gap-2 mb-4">
            <Shield className="w-5 h-5 text-green-500" />
            <h3 className="text-lg font-semibold text-gray-900">Recommendations</h3>
          </div>
          <ul className="space-y-3">
            {current_prediction.recommendations?.map((rec, index) => (
              <li key={index} className="flex items-start gap-3 p-3 bg-green-50 rounded-lg">
                <div className="w-6 h-6 rounded-full bg-green-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Zap className="w-4 h-4 text-green-600" />
                </div>
                <p className="text-sm text-green-900">{rec}</p>
              </li>
            ))}
          </ul>
        </motion.div>
      </div>

      {/* Risk Trend Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="card"
      >
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Score Trend</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={trendData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="date" stroke="#6b7280" style={{ fontSize: '12px' }} />
            <YAxis stroke="#6b7280" style={{ fontSize: '12px' }} />
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
              }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="score"
              stroke="#3b82f6"
              strokeWidth={2}
              dot={{ fill: '#3b82f6', r: 4 }}
              name="Risk Score"
            />
            <Line
              type="monotone"
              dataKey="confidence"
              stroke="#10b981"
              strokeWidth={2}
              dot={{ fill: '#10b981', r: 4 }}
              name="Confidence %"
            />
          </LineChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Feature Importance */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="card"
      >
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Top Risk Drivers (Feature Importance)</h3>
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={featureImportanceData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis type="number" stroke="#6b7280" style={{ fontSize: '12px' }} />
            <YAxis dataKey="name" type="category" stroke="#6b7280" style={{ fontSize: '11px' }} width={150} />
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '8px'
              }}
            />
            <Bar dataKey="absValue" name="Importance">
              {featureImportanceData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.value > 0 ? '#ef4444' : '#10b981'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <p className="text-xs text-gray-500 mt-2 text-center">
          Red bars indicate risk-increasing factors, green bars indicate risk-reducing factors
        </p>
      </motion.div>

      {/* Behavioral Analysis Radar */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="card"
      >
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Behavioral Risk Profile</h3>
        <ResponsiveContainer width="100%" height={400}>
          <RadarChart data={behavioralData}>
            <PolarGrid stroke="#e5e7eb" />
            <PolarAngleAxis dataKey="category" stroke="#6b7280" style={{ fontSize: '12px' }} />
            <PolarRadiusAxis angle={90} domain={[0, 100]} stroke="#6b7280" />
            <Radar
              name="Risk Level"
              dataKey="value"
              stroke="#3b82f6"
              fill="#3b82f6"
              fillOpacity={0.6}
            />
            <Legend />
          </RadarChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Portfolio Composition Features */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <FeatureCard
          icon={PieChart}
          name="Diversification"
          value={current_features?.portfolio_diversification || 0}
          category="Portfolio Composition"
        />
        <FeatureCard
          icon={Target}
          name="Concentration Index"
          value={(current_features?.concentration_index || 0).toFixed(3)}
          category="Portfolio Composition"
        />
        <FeatureCard
          icon={Calendar}
          name="Avg Holding Period"
          value={`${(current_features?.avg_holding_period || 0).toFixed(0)} days`}
          category="Trading Behavior"
        />
      </div>

      {/* Transaction Summary */}
      {transaction_summary && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="card bg-gradient-to-r from-blue-50 to-purple-50"
        >
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Transaction Activity</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-gray-600">Total Transactions</p>
              <p className="text-2xl font-bold text-gray-900">{transaction_summary.total_transactions}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Unique Stocks</p>
              <p className="text-2xl font-bold text-gray-900">{transaction_summary.unique_stocks}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Total Invested</p>
              <p className="text-2xl font-bold text-gray-900">
                ${parseFloat(transaction_summary.total_invested || 0).toLocaleString()}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Trading Period</p>
              <p className="text-sm font-semibold text-gray-900">
                {transaction_summary.first_transaction && new Date(transaction_summary.first_transaction).toLocaleDateString()}
                {' - '}
                {transaction_summary.last_transaction && new Date(transaction_summary.last_transaction).toLocaleDateString()}
              </p>
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
};

export default RiskAnalysisDashboard;
