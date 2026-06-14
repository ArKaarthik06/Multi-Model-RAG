const express = require('express');
const router = express.Router();
const {
  query,
  getHistory,
  getConversation,
  deleteConversation,
  getHistoryByDocument,
  queryValidation,
} = require('../controllers/chatController');
const { authenticate } = require('../middleware/auth');

// All chat routes require authentication
router.use(authenticate);

// @route   POST /api/chat/query
// @desc    Query a document and get an AI-generated answer
// @access  Private
router.post('/query', queryValidation, query);

// @route   GET /api/chat/history
// @desc    Get all chat sessions for the current user
// @access  Private
router.get('/history', getHistory);

// @route   GET /api/chat/document/:documentId/history
// @desc    Get chat history for a specific document
// @access  Private
router.get('/document/:documentId/history', getHistoryByDocument);

// @route   GET /api/chat/:id
// @desc    Get a full conversation by ID
// @access  Private
router.get('/:id', getConversation);

// @route   DELETE /api/chat/:id
// @desc    Delete a chat session
// @access  Private
router.delete('/:id', deleteConversation);

module.exports = router;
