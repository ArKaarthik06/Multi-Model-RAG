const fs = require('fs');
const path = require('path');
const dotenv = require('dotenv');

// Load environment variables before anything else
dotenv.config();

const app = require('./app');
const connectDB = require('./config/db');

const PORT = process.env.PORT || 5000;

/**
 * Ensure the uploads directory exists.
 * Creates it recursively if it doesn't exist.
 */
const ensureUploadDir = () => {
  const uploadDir = process.env.UPLOAD_DIR || './uploads';
  const absoluteUploadDir = path.resolve(uploadDir);

  if (!fs.existsSync(absoluteUploadDir)) {
    fs.mkdirSync(absoluteUploadDir, { recursive: true });
    console.log(`Created uploads directory: ${absoluteUploadDir}`);
  }
};

/**
 * Start the server.
 * 1. Ensure uploads directory exists
 * 2. Connect to MongoDB
 * 3. Start Express server on the configured port
 */
const startServer = async () => {
  try {
    // Ensure uploads directory exists
    ensureUploadDir();

    // Connect to MongoDB
    await connectDB();

    // Start the Express server
    app.listen(PORT, () => {
      console.log(`\n🚀 RAG Enterprise Server running on port ${PORT}`);
      console.log(`   Environment: ${process.env.NODE_ENV || 'development'}`);
      console.log(`   Health check: http://localhost:${PORT}/api/health`);
      console.log(`   Python service: ${process.env.PYTHON_SERVICE_URL || 'http://localhost:8000'}\n`);
    });
  } catch (error) {
    console.error('Failed to start server:', error.message);
    process.exit(1);
  }
};

startServer();
