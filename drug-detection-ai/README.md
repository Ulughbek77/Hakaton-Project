# AI Drug Detection System - V1 MVP

Law enforcement tool for detecting illegal drug advertisements on social media using AI and RAG architecture.

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- Node.js 18+
- Docker & Docker Compose
- VS Code (recommended)

### Step 1: Clone Repository
```bash
git clone <your-repo-url>
cd drug-detection-ai
```

### Step 2: Start Database Services
```bash
# Start PostgreSQL and Redis
docker compose up -d

# Verify services are running
docker compose ps
```

### Step 3: Setup Backend
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp ../.env.example .env

# Edit .env and add your ANTHROPIC_API_KEY (optional)
# System works in fallback mode without API key

# Initialize database and seed data
python -m app.seed_data

# Start backend server
uvicorn app.main:app --reload

# Backend runs on http://localhost:8000
```

### Step 4: Setup Frontend
```bash
# Open new terminal
cd frontend

# Install dependencies
npm install

# Create environment file
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Start development server
npm run dev

# Frontend runs on http://localhost:3000
```

### Step 5: Access Application
1. Open browser to `http://localhost:3000`
2. Login with demo credentials:
   - Username: `demo`
   - Password: `demo123`
3. Click "Analyze All 20 Posts" button
4. View results with risk scores and explanations

## 📊 System Features

### Core Capabilities
- ✅ 20 demo Instagram-style posts (high/medium/low/safe risk)
- ✅ Batch analysis with real-time progress
- ✅ RAG pipeline with vector similarity search
- ✅ Works with or without Claude API (fallback mode)
- ✅ Risk scoring (0-100)
- ✅ Code word detection
- ✅ Pattern matching
- ✅ Explainable results

### RAG Architecture
- **Embedding Model**: sentence-transformers (all-MiniLM-L6-v2)
- **Vector Database**: ChromaDB (local persistent)
- **LLM**: Claude Sonnet 4 (with fallback)
- **Collections**: 
  - drug_slang_patterns
  - flagged_messages
  - darkmarket_patterns

## 🔧 Development Workflow

### VS Code Setup
1. Install Python extension
2. Install ESLint extension
3. Select Python interpreter: `Ctrl+Shift+P` → "Python: Select Interpreter" → Choose `venv`
4. Open integrated terminal: `Ctrl+` `

### Running Tests
```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

### Database Management
```bash
# Reset database
docker compose down -v
docker compose up -d
cd backend
python -m app.seed_data
```

## 📦 Project Structure
```
drug-detection-ai/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app
│   │   ├── rag_engine.py     # RAG pipeline
│   │   ├── models.py         # Database models
│   │   ├── seed_data.py      # Demo data
│   │   └── ...
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx      # Login
│   │   │   └── feed/
│   │   │       └── page.tsx  # Main feed
│   │   └── lib/
│   │       └── api.ts        # API client
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 🌐 Deployment

### Option A: Vercel + Railway (Recommended)

#### Frontend (Vercel)
```bash
# Push to GitHub
git add .
git commit -m "Initial commit"
git push origin main

# Deploy to Vercel
# 1. Go to vercel.com
# 2. Import your GitHub repository
# 3. Framework: Next.js (auto-detected)
# 4. Add environment variable:
#    NEXT_PUBLIC_API_URL = https://your-backend-url.railway.app
# 5. Deploy
```

#### Backend (Railway)
```bash
# 1. Go to railway.app
# 2. New Project → Deploy from GitHub
# 3. Select your repository
# 4. Add PostgreSQL service (Railway will auto-provision)
# 5. Add environment variables:
#    DATABASE_URL = (auto-filled by Railway)
#    ANTHROPIC_API_KEY = sk-ant-your-key
#    SECRET_KEY = (generate with: openssl rand -hex 32)
#    ALLOWED_ORIGINS = https://your-app.vercel.app
# 6. Deploy
# 7. Run seed command in Railway terminal:
#    python -m app.seed_data
```

#### Database Setup on Railway
```bash
# After deployment, run in Railway terminal:
python -m app.seed_data
```

### Option B: All on Vercel (Limitations)

⚠️ **Note**: FastAPI on Vercel has limitations:
- No background tasks
- Stateless (no persistent ChromaDB)
- Cold starts

If using Vercel for backend:
1. Convert to serverless functions
2. Use managed vector DB (Pinecone/Weaviate)
3. Store models in external storage

## 🔐 Security Notes

### Production Checklist
- [ ] Change SECRET_KEY to random value
- [ ] Update database passwords
- [ ] Enable HTTPS
- [ ] Add rate limiting
- [ ] Implement proper RBAC
- [ ] Set DEBUG=False
- [ ] Add audit logging
- [ ] Configure CORS properly

## 📝 API Documentation

Once running, visit:
- API Docs: `http://localhost:8000/docs`
- Alternative: `http://localhost:8000/redoc`

### Key Endpoints
```
POST /api/auth/login
GET  /api/demo/posts
POST /api/analyze
POST /api/analyze/batch
GET  /api/messages
GET  /api/stats
```

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check database connection
docker compose ps

# Reset virtual environment
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Frontend API errors
```bash
# Verify backend is running
curl http://localhost:8000/health

# Check .env.local
cat .env.local
# Should show: NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Database errors
```bash
# Reset everything
docker compose down -v
docker compose up -d
cd backend
python -m app.seed_data
```

### ChromaDB errors
```bash
# Delete and reinitialize
rm -rf backend/chroma_data
python -m app.seed_data
```

## 📊 Demo Data

The system includes 20 sample posts:
- 5 High Risk (80-100): Clear drug advertisements
- 5 Medium Risk (40-79): Coded language
- 5 Low Risk (20-39): Drug discussions
- 5 Safe (0-19): Legitimate content

## 🤝 Contributing

This is a hackathon demo project for law enforcement training purposes only.

## ⚖️ Legal Notice

This system is designed for:
- ✅ Detection and analysis
- ✅ Law enforcement training
- ✅ Educational purposes

NOT for:
- ❌ Operational surveillance without warrants
- ❌ Privacy violations
- ❌ Entrapment

## 📄 License

MIT License - See LICENSE file

---

**Built for AI Hackathon 2025**  
**Purpose**: Law enforcement drug trafficking detection system