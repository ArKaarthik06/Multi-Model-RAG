const express = require('express');
const router = express.Router();
const {
  upload: uploadDocument,
  list,
  getOne,
  deleteDocument,
  getStatus,
} = require('../controllers/documentController');
const { authenticate } = require('../middleware/auth');
const upload = require('../middleware/upload');

// All document routes require authentication
router.use(authenticate);

// @route   POST /api/documents/upload
// @desc    Upload a PDF document
// @access  Private
router.post('/upload', upload.single('document'), uploadDocument);

// @route   GET /api/documents
// @desc    List all documents for current user
// @access  Private
router.get('/', list);

// @route   GET /api/documents/:id
// @desc    Get a single document by ID
// @access  Private
router.get('/:id', getOne);

// @route   GET /api/documents/:id/status
// @desc    Get document processing status
// @access  Private
router.get('/:id/status', getStatus);

// @route   DELETE /api/documents/:id
// @desc    Delete a document
// @access  Private
router.delete('/:id', deleteDocument);

module.exports = router;
