const axios = require('axios');

const PYTHON_SERVICE_URL = process.env.PYTHON_SERVICE_URL || 'http://localhost:8000';

// Create an axios instance with default config for the Python microservice
const pythonClient = axios.create({
  baseURL: PYTHON_SERVICE_URL,
  timeout: 300000, // 5 minute timeout for processing operations
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Send a document to the Python service for processing (text extraction, chunking, embedding).
 * @param {string} filePath - Absolute path to the uploaded file
 * @param {string} collectionName - Name for the ChromaDB collection
 * @param {string} docId - MongoDB document ID for status callbacks
 * @returns {Promise<Object>} Processing result from Python service
 */
const processDocument = async (filePath, collectionName, docId) => {
  const response = await pythonClient.post('/process', {
    file_path: filePath,
    collection_name: collectionName,
    doc_id: docId,
  });
  return response.data;
};

/**
 * Query a document's ChromaDB collection via the Python service.
 * @param {string} question - The user's question
 * @param {string} collectionName - ChromaDB collection name to query
 * @param {Array} chatHistory - Array of past messages [{role, content}]
 * @param {number} k - Number of results to retrieve (default 5)
 * @returns {Promise<Object>} Query result containing answer, source chunks, and rewritten_query
 */
const queryDocument = async (question, collectionName, chatHistory = [], k = 5) => {
  const response = await pythonClient.post('/query', {
    question,
    collection_name: collectionName,
    chat_history: chatHistory,
    k,
    use_reranker: true,
  });
  return response.data;
};

/**
 * Delete a ChromaDB collection via the Python service.
 * @param {string} collectionName - Name of the collection to delete
 * @returns {Promise<Object>} Deletion result
 */
const deleteCollection = async (collectionName) => {
  const response = await pythonClient.delete(`/collection/${collectionName}`);
  return response.data;
};

module.exports = {
  processDocument,
  queryDocument,
  deleteCollection,
};
