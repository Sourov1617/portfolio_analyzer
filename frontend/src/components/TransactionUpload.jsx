import React, { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileText, CheckCircle, XCircle, AlertCircle, Download, Trash2 } from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import Papa from 'papaparse';
import { transactionAPI } from '../lib/api';
import toast from 'react-hot-toast';

const TransactionUpload = ({ portfolioId, onSuccess }) => {
  const [transactions, setTransactions] = useState([]);
  const [validationErrors, setValidationErrors] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);

  const validateTransaction = (txn, index) => {
    const errors = [];
    const required = ['transaction_date', 'stock_symbol', 'action', 'quantity', 'price'];
    
    required.forEach(field => {
      if (!txn[field]) {
        errors.push(`Row ${index + 1}: Missing ${field}`);
      }
    });

    if (txn.action && !['BUY', 'SELL'].includes(txn.action.toUpperCase())) {
      errors.push(`Row ${index + 1}: Action must be BUY or SELL`);
    }

    if (txn.quantity && (isNaN(txn.quantity) || parseFloat(txn.quantity) <= 0)) {
      errors.push(`Row ${index + 1}: Invalid quantity`);
    }

    if (txn.price && (isNaN(txn.price) || parseFloat(txn.price) <= 0)) {
      errors.push(`Row ${index + 1}: Invalid price`);
    }

    return errors;
  };

  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results) => {
        const data = results.data;
        const errors = [];

        // Validate all transactions
        data.forEach((txn, index) => {
          const txnErrors = validateTransaction(txn, index);
          errors.push(...txnErrors);
        });

        if (errors.length > 0) {
          setValidationErrors(errors);
          toast.error(`Found ${errors.length} validation errors`);
        } else {
          setTransactions(data);
          setValidationErrors([]);
          toast.success(`Loaded ${data.length} transactions`);
        }
      },
      error: (error) => {
        toast.error(`Failed to parse CSV: ${error.message}`);
      }
    });
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.ms-excel': ['.csv']
    },
    maxFiles: 1
  });

  const handleUpload = async () => {
    if (transactions.length === 0) {
      toast.error('No transactions to upload');
      return;
    }

    setUploading(true);
    try {
      // Format transactions for API
      const formattedTransactions = transactions.map(txn => ({
        transaction_date: txn.transaction_date,
        stock_symbol: txn.stock_symbol.toUpperCase(),
        stock_name: txn.stock_name || '',
        action: txn.action.toUpperCase(),
        quantity: parseFloat(txn.quantity),
        price: parseFloat(txn.price),
        fees: txn.fees ? parseFloat(txn.fees) : 0,
        sector: txn.sector || '',
        notes: txn.notes || ''
      }));

      const response = await transactionAPI.bulkUpload(portfolioId, formattedTransactions);
      setUploadResult(response.data);
      
      if (response.data.errors.length === 0) {
        toast.success(`Successfully uploaded ${response.data.inserted} transactions!`);
        setTransactions([]);
        onSuccess && onSuccess();
      } else {
        toast.warning(`Uploaded ${response.data.inserted} transactions with ${response.data.errors.length} errors`);
      }
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to upload transactions');
    } finally {
      setUploading(false);
    }
  };

  const clearTransactions = () => {
    setTransactions([]);
    setValidationErrors([]);
    setUploadResult(null);
  };

  const downloadTemplate = () => {
    const template = `transaction_date,stock_symbol,stock_name,action,quantity,price,fees,sector,notes
2023-01-15,AAPL,Apple Inc,BUY,10,150.00,5.00,Technology,Initial purchase
2023-02-10,GOOGL,Alphabet Inc,BUY,5,95.00,2.50,Technology,
2023-03-05,AAPL,Apple Inc,SELL,5,165.00,2.50,Technology,Partial profit taking`;
    
    const blob = new Blob([template], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'transaction_template.csv';
    a.click();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Upload Transactions</h2>
          <p className="text-gray-600 mt-1">Import your transaction history from CSV</p>
        </div>
        <button
          onClick={downloadTemplate}
          className="btn btn-secondary flex items-center gap-2"
        >
          <Download className="w-4 h-4" />
          Download Template
        </button>
      </div>

      {/* Upload Area */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="card"
      >
        <div
          {...getRootProps()}
          className={`
            border-2 border-dashed rounded-lg p-12 text-center cursor-pointer
            transition-all duration-200
            ${isDragActive 
              ? 'border-blue-500 bg-blue-50' 
              : 'border-gray-300 hover:border-blue-400 hover:bg-gray-50'
            }
          `}
        >
          <input {...getInputProps()} />
          <Upload className={`w-16 h-16 mx-auto mb-4 ${isDragActive ? 'text-blue-500' : 'text-gray-400'}`} />
          <p className="text-lg font-semibold text-gray-700 mb-2">
            {isDragActive ? 'Drop the CSV file here' : 'Drag & drop CSV file here'}
          </p>
          <p className="text-sm text-gray-500">or click to select file</p>
          <p className="text-xs text-gray-400 mt-4">
            Supported format: CSV with required columns
          </p>
        </div>

        {/* CSV Format Info */}
        <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
          <p className="text-sm font-semibold text-blue-900 mb-2">Required CSV Columns:</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
            <span className="px-2 py-1 bg-white rounded text-blue-700">transaction_date</span>
            <span className="px-2 py-1 bg-white rounded text-blue-700">stock_symbol</span>
            <span className="px-2 py-1 bg-white rounded text-blue-700">action (BUY/SELL)</span>
            <span className="px-2 py-1 bg-white rounded text-blue-700">quantity</span>
            <span className="px-2 py-1 bg-white rounded text-blue-700">price</span>
          </div>
          <p className="text-xs text-blue-700 mt-2">
            Optional: stock_name, fees, sector, notes
          </p>
        </div>
      </motion.div>

      {/* Validation Errors */}
      <AnimatePresence>
        {validationErrors.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="card border-red-200 bg-red-50"
          >
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <h3 className="text-sm font-semibold text-red-900 mb-2">
                  Validation Errors ({validationErrors.length})
                </h3>
                <ul className="text-xs text-red-700 space-y-1 max-h-40 overflow-y-auto">
                  {validationErrors.slice(0, 10).map((error, index) => (
                    <li key={index}>• {error}</li>
                  ))}
                  {validationErrors.length > 10 && (
                    <li className="text-red-600 font-semibold">
                      ... and {validationErrors.length - 10} more errors
                    </li>
                  )}
                </ul>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Transactions Preview */}
      <AnimatePresence>
        {transactions.length > 0 && validationErrors.length === 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="card"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <FileText className="w-5 h-5 text-blue-500" />
                <h3 className="text-lg font-semibold text-gray-900">
                  Transactions Preview ({transactions.length})
                </h3>
              </div>
              <button
                onClick={clearTransactions}
                className="text-sm text-red-600 hover:text-red-700 flex items-center gap-1"
              >
                <Trash2 className="w-4 h-4" />
                Clear
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-50 border-b">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600">Date</th>
                    <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600">Symbol</th>
                    <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600">Action</th>
                    <th className="px-4 py-2 text-right text-xs font-semibold text-gray-600">Quantity</th>
                    <th className="px-4 py-2 text-right text-xs font-semibold text-gray-600">Price</th>
                    <th className="px-4 py-2 text-right text-xs font-semibold text-gray-600">Value</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.slice(0, 10).map((txn, index) => (
                    <tr key={index} className="border-b hover:bg-gray-50">
                      <td className="px-4 py-2 text-gray-700">{txn.transaction_date}</td>
                      <td className="px-4 py-2 font-semibold text-gray-900">{txn.stock_symbol}</td>
                      <td className="px-4 py-2">
                        <span className={`badge ${txn.action?.toUpperCase() === 'BUY' ? 'badge-success' : 'badge-danger'}`}>
                          {txn.action?.toUpperCase()}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-right text-gray-700">{parseFloat(txn.quantity).toFixed(2)}</td>
                      <td className="px-4 py-2 text-right text-gray-700">${parseFloat(txn.price).toFixed(2)}</td>
                      <td className="px-4 py-2 text-right font-semibold text-gray-900">
                        ${(parseFloat(txn.quantity) * parseFloat(txn.price)).toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {transactions.length > 10 && (
                <p className="text-xs text-gray-500 text-center py-3">
                  ... and {transactions.length - 10} more transactions
                </p>
              )}
            </div>

            {/* Upload Button */}
            <div className="mt-6 flex justify-end">
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="btn btn-primary flex items-center gap-2"
              >
                {uploading ? (
                  <>
                    <div className="spinner" />
                    Uploading...
                  </>
                ) : (
                  <>
                    <Upload className="w-4 h-4" />
                    Upload {transactions.length} Transactions
                  </>
                )}
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Upload Result */}
      <AnimatePresence>
        {uploadResult && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="card border-2 border-green-200 bg-green-50"
          >
            <div className="flex items-start gap-3">
              <CheckCircle className="w-6 h-6 text-green-500 flex-shrink-0" />
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-green-900 mb-2">
                  Upload Complete!
                </h3>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-green-700">
                      <span className="font-semibold">{uploadResult.inserted}</span> transactions uploaded successfully
                    </p>
                  </div>
                  {uploadResult.errors.length > 0 && (
                    <div>
                      <p className="text-orange-700">
                        <span className="font-semibold">{uploadResult.errors.length}</span> transactions failed
                      </p>
                    </div>
                  )}
                </div>

                {uploadResult.failed && uploadResult.failed.length > 0 && (
                  <details className="mt-4">
                    <summary className="text-xs text-orange-600 cursor-pointer hover:text-orange-700">
                      View Failed Transactions ({uploadResult.failed.length})
                    </summary>
                    <ul className="mt-2 text-xs text-orange-700 space-y-1 max-h-32 overflow-y-auto">
                      {uploadResult.failed.map((failed, index) => (
                        <li key={index}>
                          Row {failed.row}: {failed.error}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default TransactionUpload;
