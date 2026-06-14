# Enterprise RAG System

A robust Retrieval-Augmented Generation (RAG) system with a Node.js/Express backend, React frontend, and a Python FastAPI microservice for AI processing.

## Architecture
- **Frontend**: React (Vite)
- **Backend**: Node.js + Express + MongoDB
- **AI Microservice**: Python FastAPI + LangChain + Unstructured.io + ChromaDB

---

## Prerequisites
- Node.js (v18+)
- Python 3.10+
- MongoDB running locally on port 27017

## Getting Started

### 1. Python Microservice
Navigate to the `python-service` directory:
```bash
cd python-service
# Create a virtual environment
python -m venv venv
# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file and add your OpenAI API Key (or edit the existing .env)
# OPENAI_API_KEY=your_openai_key_here

# Run the FastAPI server
uvicorn app.main:app --reload
```

### 2. Express Backend
In a new terminal window, navigate to the `server` directory:
```bash
cd server

# Install dependencies
npm install

# Start the server (runs on port 5000 by default)
npm start
```

### 3. React Frontend
In a third terminal window, navigate to the `client` directory:
```bash
cd client

# Install dependencies
npm install

# Start the Vite development server
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser to view the application.

---

## Features
- **User Authentication**: Register and login securely using JWT.
- **Document Management**: Upload PDFs for processing.
- **Contextual Querying**: Chat interface to ask questions about your documents and get accurate, AI-generated answers with source context.
