const { body, validationResult } = require('express-validator');
const ChatHistory = require('../models/ChatHistory');
const Document = require('../models/Document');
const pythonService = require('../services/pythonService');

/**
 * Validation rules for the query endpoint.
 */
const queryValidation = [
  body('question')
    .trim()
    .notEmpty()
    .withMessage('Question is required')
    .isLength({ max: 2000 })
    .withMessage('Question must not exceed 2000 characters'),
  body('documentId')
    .notEmpty()
    .withMessage('Document ID is required')
    .isMongoId()
    .withMessage('Invalid document ID'),
  body('chatId')
    .optional()
    .isMongoId()
    .withMessage('Invalid chat ID'),
];

/**
 * Query a document and save the conversation to chat history.
 * POST /api/chat/query
 */
const query = async (req, res, next) => {
  try {
    // Check for validation errors
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({
        success: false,
        message: 'Validation failed',
        errors: errors.array().map((e) => e.msg),
      });
    }

    const { question, documentId, chatId } = req.body;

    // Find the document and verify ownership
    const document = await Document.findOne({
      _id: documentId,
      userId: req.user._id,
    });

    if (!document) {
      return res.status(404).json({
        success: false,
        message: 'Document not found',
      });
    }

    // Check if document is ready for querying
    if (document.status !== 'ready') {
      return res.status(400).json({
        success: false,
        message: `Document is not ready for querying. Current status: ${document.status}`,
      });
    }

    if (!document.chromaCollection) {
      return res.status(400).json({
        success: false,
        message: 'Document has no associated ChromaDB collection',
      });
    }

    // Find existing chat session to extract history for multi-turn context
    let chat = await ChatHistory.findOne({
      documentId,
      userId: req.user._id,
    });

    const pastMessages = chat
      ? chat.messages.slice(-6).map((m) => ({
          role: m.role,
          content: m.content,
        }))
      : [];

    // Call Python service to query the document with history
    let queryResult;
    try {
      queryResult = await pythonService.queryDocument(
        question,
        document.chromaCollection,
        pastMessages
      );
    } catch (error) {
      const errorMessage =
        error.response?.data?.detail ||
        error.response?.data?.message ||
        error.message ||
        'Query failed';
      return res.status(502).json({
        success: false,
        message: `Failed to query document: ${errorMessage}`,
      });
    }

    // Build message objects
    const userMessage = {
      role: 'user',
      content: question,
      sources: [],
      timestamp: new Date(),
    };

    const assistantMessage = {
      role: 'assistant',
      content: queryResult.answer || 'No answer available.',
      sources: (queryResult.sources || []).map((s) => ({
        chunkId: s.chunk_id || s.chunkId || '',
        score: s.score || 0,
        text: s.text || '',
        type: s.type || 'text',
      })),
      timestamp: new Date(),
    };

    // Save conversation to chat history
    if (chat) {
      chat.messages.push(userMessage, assistantMessage);
      await chat.save();
    } else {
      const title = question.length > 50 ? question.substring(0, 50) + '...' : question;
      chat = await ChatHistory.create({
        userId: req.user._id,
        documentId,
        messages: [userMessage, assistantMessage],
        title,
      });
    }

    res.status(200).json({
      success: true,
      data: {
        chatId: chat._id,
        answer: assistantMessage.content,
        sources: assistantMessage.sources,
        rewrittenQuery: queryResult.rewritten_query || null,
      },
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Get all chat sessions for the current user.
 * GET /api/chat/history
 */
const getHistory = async (req, res, next) => {
  try {
    const page = parseInt(req.query.page, 10) || 1;
    const limit = parseInt(req.query.limit, 10) || 20;
    const skip = (page - 1) * limit;

    const [chats, total] = await Promise.all([
      ChatHistory.find({ userId: req.user._id })
        .select('title documentId createdAt updatedAt')
        .populate('documentId', 'originalName')
        .sort({ updatedAt: -1 })
        .skip(skip)
        .limit(limit),
      ChatHistory.countDocuments({ userId: req.user._id }),
    ]);

    res.status(200).json({
      success: true,
      data: {
        chats,
        pagination: {
          page,
          limit,
          total,
          pages: Math.ceil(total / limit),
        },
      },
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Get a full conversation by ID.
 * GET /api/chat/:id
 */
const getConversation = async (req, res, next) => {
  try {
    const chat = await ChatHistory.findOne({
      _id: req.params.id,
      userId: req.user._id,
    }).populate('documentId', 'originalName status');

    if (!chat) {
      return res.status(404).json({
        success: false,
        message: 'Chat session not found',
      });
    }

    res.status(200).json({
      success: true,
      data: { chat },
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Delete a chat session.
 * DELETE /api/chat/:id
 */
const deleteConversation = async (req, res, next) => {
  try {
    const chat = await ChatHistory.findOne({
      _id: req.params.id,
      userId: req.user._id,
    });

    if (!chat) {
      return res.status(404).json({
        success: false,
        message: 'Chat session not found',
      });
    }

    await ChatHistory.findByIdAndDelete(chat._id);

    res.status(200).json({
      success: true,
      message: 'Chat session deleted successfully',
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Get history by document ID.
 * GET /api/chat/document/:documentId/history
 */
const getHistoryByDocument = async (req, res, next) => {
  try {
    const chat = await ChatHistory.findOne({
      documentId: req.params.documentId,
      userId: req.user._id,
    });

    res.status(200).json({
      success: true,
      data: { messages: chat ? chat.messages : [] },
    });
  } catch (error) {
    next(error);
  }
};

module.exports = {
  query,
  getHistory,
  getConversation,
  deleteConversation,
  getHistoryByDocument,
  queryValidation,
};
