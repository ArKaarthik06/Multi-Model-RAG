const path = require('path');
const fs = require('fs');
const Document = require('../models/Document');
const pythonService = require('../services/pythonService');

/**
 * Upload a document (PDF), create a Document record, and trigger async processing.
 * POST /api/documents/upload
 */
const upload = async (req, res, next) => {
  try {
    if (!req.file) {
      return res.status(400).json({
        success: false,
        message: 'No file uploaded. Please upload a PDF file.',
      });
    }

    // Create a unique collection name for ChromaDB
    const collectionName = `doc_${req.user._id}_${Date.now()}`;

    // Create document record in MongoDB
    const document = await Document.create({
      userId: req.user._id,
      originalName: req.file.originalname,
      storagePath: req.file.path,
      fileSize: req.file.size,
      mimeType: req.file.mimetype,
      status: 'uploaded',
      chromaCollection: collectionName,
    });

    // Trigger async processing via Python service (fire-and-forget)
    const absolutePath = path.resolve(req.file.path);

    // Update status to processing
    document.status = 'processing';
    await document.save();

    // Fire the processing call asynchronously
    pythonService
      .processDocument(absolutePath, collectionName, document._id.toString())
      .then(async (result) => {
        // Update document status to ready on success
        await Document.findByIdAndUpdate(document._id, {
          status: 'ready',
          chunkCount: result.chunk_count || 0,
          metadata: result.metadata || {},
        });
        console.log(`Document ${document._id} processed successfully`);
      })
      .catch(async (error) => {
        // Update document status to failed on error
        const errorMessage =
          error.response?.data?.detail ||
          error.response?.data?.message ||
          error.message ||
          'Processing failed';
        await Document.findByIdAndUpdate(document._id, {
          status: 'failed',
          errorMessage,
        });
        console.error(`Document ${document._id} processing failed:`, errorMessage);
      });

    res.status(201).json({
      success: true,
      message: 'Document uploaded successfully. Processing has started.',
      data: { document },
    });
  } catch (error) {
    next(error);
  }
};

/**
 * List all documents for the currently authenticated user.
 * GET /api/documents
 */
const list = async (req, res, next) => {
  try {
    const page = parseInt(req.query.page, 10) || 1;
    const limit = parseInt(req.query.limit, 10) || 20;
    const skip = (page - 1) * limit;

    const [documents, total] = await Promise.all([
      Document.find({ userId: req.user._id })
        .sort({ createdAt: -1 })
        .skip(skip)
        .limit(limit),
      Document.countDocuments({ userId: req.user._id }),
    ]);

    res.status(200).json({
      success: true,
      data: {
        documents,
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
 * Get a single document by ID (must belong to the current user).
 * GET /api/documents/:id
 */
const getOne = async (req, res, next) => {
  try {
    const document = await Document.findOne({
      _id: req.params.id,
      userId: req.user._id,
    });

    if (!document) {
      return res.status(404).json({
        success: false,
        message: 'Document not found',
      });
    }

    res.status(200).json({
      success: true,
      data: { document },
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Delete a document and its associated ChromaDB collection.
 * DELETE /api/documents/:id
 */
const deleteDocument = async (req, res, next) => {
  try {
    const document = await Document.findOne({
      _id: req.params.id,
      userId: req.user._id,
    });

    if (!document) {
      return res.status(404).json({
        success: false,
        message: 'Document not found',
      });
    }

    // Delete the file from disk
    if (document.storagePath && fs.existsSync(document.storagePath)) {
      fs.unlinkSync(document.storagePath);
    }

    // Delete ChromaDB collection via Python service (best-effort)
    if (document.chromaCollection) {
      try {
        await pythonService.deleteCollection(document.chromaCollection);
      } catch (error) {
        console.warn(
          `Failed to delete ChromaDB collection ${document.chromaCollection}:`,
          error.message
        );
        // Continue with document deletion even if ChromaDB cleanup fails
      }
    }

    // Delete the document record from MongoDB
    await Document.findByIdAndDelete(document._id);

    res.status(200).json({
      success: true,
      message: 'Document deleted successfully',
    });
  } catch (error) {
    next(error);
  }
};

/**
 * Get the processing status of a document.
 * GET /api/documents/:id/status
 */
const getStatus = async (req, res, next) => {
  try {
    const document = await Document.findOne({
      _id: req.params.id,
      userId: req.user._id,
    }).select('status chunkCount errorMessage originalName');

    if (!document) {
      return res.status(404).json({
        success: false,
        message: 'Document not found',
      });
    }

    res.status(200).json({
      success: true,
      data: {
        id: document._id,
        originalName: document.originalName,
        status: document.status,
        chunkCount: document.chunkCount,
        errorMessage: document.errorMessage,
      },
    });
  } catch (error) {
    next(error);
  }
};

module.exports = {
  upload,
  list,
  getOne,
  deleteDocument,
  getStatus,
};
