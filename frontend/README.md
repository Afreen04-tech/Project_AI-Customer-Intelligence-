# NexaOps AI
## Enterprise Customer and Support Intelligence Platform

NexaOps AI is an AI-powered enterprise intelligence platform that brings customer analytics, machine learning, support ticket intelligence, document analysis, Retrieval-Augmented Generation (RAG), and AI-assisted operations into one unified workspace.

The platform uses a React frontend and Python FastAPI backend to help users analyze business data, explore machine learning insights, search documents, and interact with AI-powered features.

## Key Features

### 1. Enterprise Dashboard
- Centralized enterprise overview.
- Customer and platform statistics.
- Analytics chart availability.
- Machine learning model reports.
- Navigation across platform modules.

### 2. Customer Analytics
- Customer data preprocessing and cleaning.
- Exploratory Data Analysis (EDA).
- Revenue analysis.
- Customer churn analysis.
- Customer segmentation.
- Matplotlib visualizations.

### 3. Machine Learning
- Revenue prediction models.
- Customer churn prediction.
- K-Means clustering.
- Model comparison and evaluation.
- Saved machine learning model artifacts.

### 4. Support Ticket Intelligence
- Support ticket classification.
- Ticket category and priority prediction.
- Sentiment analysis.
- Word2Vec text representation.
- DistilBERT transformer-based model.
- PyTorch ticket classification model.
- Named Entity Recognition and entity extraction.

### 5. Document Analyzer
- PDF, DOCX, and TXT document uploads.
- Document text extraction.
- Document summaries and entity information.
- Duplicate document detection.
- Automatic document indexing for knowledge retrieval.

### 6. RAG Knowledge Base and Chat
- Document ingestion and text chunking.
- Sentence Transformer embeddings.
- Semantic document retrieval.
- Hybrid retrieval components.
- PostgreSQL with pgvector.
- Document-based question answering.
- Source-aware responses.

### 7. AI Operations
- AI Operations Agent modules.
- Agent tools and execution engine.
- Approval and audit functionality.

## Technology Stack

**Backend**
- Python
- FastAPI
- Pandas
- NumPy

**Machine Learning and AI**
- Scikit-learn
- PyTorch
- Hugging Face Transformers
- Sentence Transformers
- Word2Vec
- BM25

**Database**
- PostgreSQL
- pgvector

**Frontend**
- React
- Vite
- JavaScript
- CSS
- Lucide React

**Development Tools**
- VS Code
- Git
- Docker
- Jupyter Notebook
- pytest

## Project Structure

```text
project/
│
├── backend/
│   ├── api/
│   ├── agent/
│   ├── ml/
│   │   ├── models/
│   │   ├── ticket_models/
│   │   └── ticket_reports/
│   ├── preprocessing/
│   ├── rag/
│   └── data/
│
├── frontend/
│   ├── src/
│   └── public/
│
├── notebooks/
│   └── NexaOps_EDA.ipynb
│
├── artifacts/
│   └── charts/
│
├── tests/
├── sample_50_documents/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python
- Node.js and npm
- Docker
- PostgreSQL with pgvector for RAG database functionality

### 1. Create a Python Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Install Python Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the required database connection and application settings in `.env`.

Do not commit passwords, API keys, or sensitive credentials to GitHub.

## Running the Application

### 1. Start the Backend

Open a PowerShell terminal from the project root:

```powershell
cd backend
python -m uvicorn api.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 2. Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

`http://localhost:5173`

## Running the EDA Pipeline

From the project root:

```powershell
python backend/preprocessing/eda.py
```

The Jupyter notebook is available at:

`notebooks/NexaOps_EDA.ipynb`

Generated charts and reports are stored in the project's artifacts and data report directories.

## Running Tests

From the project root:

```powershell
python -m pytest -v
```

Review the test output for collection errors, failures, and passed tests.

## Data and Security

- Sample datasets are intended for development and assessment purposes.
- Do not expose confidential customer or business information.
- Store credentials and API keys in local environment variables.
- Keep `.env` out of version control.
- Configure database access before using database-dependent features.

## Project Objective

The objective of NexaOps AI is to combine customer intelligence, business analytics, support ticket automation, document-based knowledge retrieval, and AI-assisted operational workflows into a unified enterprise platform.

The project demonstrates the integration of web development, data analytics, machine learning, natural language processing, and retrieval-augmented generation in an enterprise-oriented application.