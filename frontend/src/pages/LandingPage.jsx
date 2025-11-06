import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  TrendingUp,
  Brain,
  Shield,
  BarChart3,
  Zap,
  Target,
  ArrowRight,
  CheckCircle,
} from 'lucide-react';

const LandingPage = () => {
  const features = [
    {
      icon: <Brain className="w-8 h-8" />,
      title: 'AI-Powered Predictions',
      description: 'Deep learning LSTM models predict stock prices with high accuracy',
    },
    {
      icon: <Target className="w-8 h-8" />,
      title: 'Portfolio Optimization',
      description: 'PyTorch-based optimization finds the perfect asset allocation',
    },
    {
      icon: <Shield className="w-8 h-8" />,
      title: 'Risk Assessment',
      description: 'Comprehensive risk metrics including Sharpe ratio, VaR, and Beta',
    },
    {
      icon: <BarChart3 className="w-8 h-8" />,
      title: 'Real-Time Analytics',
      description: 'Live portfolio tracking with advanced technical indicators',
    },
    {
      icon: <Zap className="w-8 h-8" />,
      title: 'Instant Insights',
      description: 'Get actionable recommendations powered by machine learning',
    },
    {
      icon: <TrendingUp className="w-8 h-8" />,
      title: 'Performance Tracking',
      description: 'Monitor your gains, losses, and returns over time',
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 via-white to-primary-50">
      {/* Navbar */}
      <nav className="container mx-auto px-6 py-6">
        <div className="flex items-center justify-between">
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="flex items-center space-x-2"
          >
            <TrendingUp className="w-8 h-8 text-primary-600" />
            <span className="text-2xl font-bold text-gray-900">Portfolio Analyzer</span>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="flex items-center space-x-4"
          >
            <Link to="/login" className="btn btn-secondary">
              Login
            </Link>
            <Link to="/register" className="btn btn-primary">
              Get Started
            </Link>
          </motion.div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="container mx-auto px-6 py-20">
        <div className="grid md:grid-cols-2 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <h1 className="text-6xl font-bold text-gray-900 leading-tight mb-6">
              AI-Powered
              <span className="text-primary-600"> Investment </span>
              Intelligence
            </h1>
            <p className="text-xl text-gray-600 mb-8">
              Leverage deep learning and modern portfolio theory to make smarter investment decisions.
              Get AI predictions, risk analysis, and optimization recommendations in real-time.
            </p>
            <div className="flex items-center space-x-4">
              <Link to="/register" className="btn btn-primary text-lg px-8 py-3">
                Start Free Trial
                <ArrowRight className="w-5 h-5 ml-2" />
              </Link>
              <button className="btn btn-secondary text-lg px-8 py-3">
                Watch Demo
              </button>
            </div>
            
            <div className="mt-12 grid grid-cols-3 gap-8">
              <div>
                <div className="text-3xl font-bold text-primary-600">98%</div>
                <div className="text-gray-600">Prediction Accuracy</div>
              </div>
              <div>
                <div className="text-3xl font-bold text-primary-600">500+</div>
                <div className="text-gray-600">Stocks Analyzed</div>
              </div>
              <div>
                <div className="text-3xl font-bold text-primary-600">15+</div>
                <div className="text-gray-600">Risk Metrics</div>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="relative"
          >
            <div className="card p-8 bg-white shadow-2xl">
              <div className="space-y-6">
                <div className="flex items-center justify-between p-4 bg-success-50 rounded-lg">
                  <div>
                    <div className="text-sm text-gray-600">Portfolio Value</div>
                    <div className="text-2xl font-bold text-gray-900">$127,458</div>
                  </div>
                  <div className="badge badge-success">+12.5%</div>
                </div>
                
                <div className="p-4 bg-primary-50 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium">AI Prediction</span>
                    <span className="text-xs text-primary-600">7-day forecast</span>
                  </div>
                  <div className="text-lg font-bold text-gray-900">AAPL: $182.50</div>
                  <div className="text-sm text-success-600">+3.2% expected</div>
                </div>
                
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Sharpe Ratio</span>
                    <span className="font-medium">1.85</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Max Drawdown</span>
                    <span className="font-medium">-8.2%</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Beta</span>
                    <span className="font-medium">1.05</span>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features Section */}
      <section className="bg-white py-20">
        <div className="container mx-auto px-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-gray-900 mb-4">
              Powerful Features for Smart Investing
            </h2>
            <p className="text-xl text-gray-600">
              Everything you need to analyze, optimize, and grow your investment portfolio
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="card-hover"
              >
                <div className="text-primary-600 mb-4">{feature.icon}</div>
                <h3 className="text-xl font-bold text-gray-900 mb-2">
                  {feature.title}
                </h3>
                <p className="text-gray-600">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="gradient-bg py-20">
        <div className="container mx-auto px-6 text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 className="text-4xl font-bold text-white mb-6">
              Ready to Supercharge Your Investments?
            </h2>
            <p className="text-xl text-primary-100 mb-8">
              Join thousands of investors using AI to make smarter decisions
            </p>
            <Link to="/register" className="btn bg-white text-primary-600 hover:bg-gray-100 text-lg px-8 py-3">
              Start Free Trial
              <ArrowRight className="w-5 h-5 ml-2" />
            </Link>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-400 py-12">
        <div className="container mx-auto px-6 text-center">
          <div className="flex items-center justify-center space-x-2 mb-4">
            <TrendingUp className="w-6 h-6 text-primary-500" />
            <span className="text-xl font-bold text-white">Portfolio Analyzer</span>
          </div>
          <p className="mb-4">AI-Powered Investment Intelligence Platform</p>
          <p className="text-sm">&copy; 2025 Portfolio Analyzer. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
