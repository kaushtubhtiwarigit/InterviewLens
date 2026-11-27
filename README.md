# InterviewLens

**AI-Powered Video Interview Analysis System**

A complete, locally-runnable platform for recording video interview responses and receiving comprehensive AI-powered feedback using open-source models.

---

## 🎯 Overview

InterviewLens helps job candidates improve their interview skills by providing detailed, AI-driven analysis of video interview responses. Record your answers to common interview questions and receive feedback on content quality, communication effectiveness, and presentation skills—all processed locally with no paid APIs required.

### Key Features

✨ **Video Recording** - Browser-based recording with webcam and microphone  
🤖 **AI Analysis** - Local processing using Whisper, spaCy, OpenCV, and Ollama  
📊 **Detailed Feedback** - Comprehensive reports with scores, strengths, and improvements  
📈 **Progress Tracking** - View history and compare performance over time  
⚡ **Real-time Updates** - WebSocket notifications during processing  
🔒 **Secure** - JWT authentication, local data storage

---

## 🛠️ Technology Stack

### Frontend
- **React 18** with TypeScript
- **Tailwind CSS** for styling
- **React Router** for navigation
- **MediaRecorder API** for video capture
- **WebSocket** for real-time updates

### Backend
- **FastAPI** (Python 3.11)
- **PostgreSQL** with SQLAlchemy ORM
- **JWT** authentication
- **Async** video processing

### AI & Processing
- **Whisper** - Speech-to-text transcription
- **spaCy** - NLP and text analysis
- **Ollama** (Llama2) - LLM-powered feedback generation
- **OpenCV** - Video frame analysis
- **FFmpeg** - Audio/video processing

### Infrastructure
- **Docker & Docker Compose**
- **PostgreSQL 15**
- **Python 3.11**
- **Node 20**

---

## 📋 Prerequisites

Before you begin, ensure you have:

1. **Docker Desktop** (20.10+)  
   [Download here](https://docs.docker.com/get-docker/)

2. **Ollama** (for local LLM)  
   [Download here](https://ollama.com/download)

3. **8GB RAM minimum** (16GB recommended)

4. **20GB free disk space**

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/InterviewLens.git
cd InterviewLens
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local development)
```

### 3. Start Ollama

```bash
# In a separate terminal
ollama serve

# Pull the model (first time only)
ollama pull llama2
```

Verify Ollama is running:
```bash
curl http://localhost:11434/api/tags
```

### 4. Start the Application

```bash
docker-compose up --build
```

**First run takes 5-10 minutes** to download Whisper models and spaCy data.

### 5. Access the Application

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### 6. Create Account & Start Recording

1. Register a new account
2. Log in with your credentials
3. Click "Start New Interview"
4. Select a question
5. Record your video response
6. Submit and wait for AI analysis (2-5 minutes)
7. View your detailed assessment report

---

## 📱 Features in Detail

### Video Recording Interface
- 6-step wizard workflow
- Live camera preview
- Recording timer
- Review before submission
- Retake option

### AI Analysis Pipeline
1. **Audio Extraction** - FFmpeg converts video to audio
2. **Transcription** - Whisper transcribes speech to text
3. **Speech Analysis** - spaCy analyzes vocabulary, grammar, filler words
4. **Video Analysis** - OpenCV checks lighting, face visibility, stability
5. **AI Feedback** - Ollama generates personalized recommendations
6. **Report Generation** - Complete assessment with scores

### Assessment Report
- **Overall Score** (0-100) with breakdown:
  - Answer Quality (50%)
  - Communication (30%)
  - Presentation (20%)
- **Detailed Feedback** for each dimension
- **Strengths** - What you did well
- **Improvements** - Areas to work on
- **Recommendations** - Actionable next steps
- **Detailed Metrics** - WPM, filler words, vocabulary, video quality

### Interview History
- View all past assessments
- Filter by category, difficulty, score
- Track average scores over time
- Identify best performing categories
- Visual trend charts

---

## 🧪 Development Setup

### Backend Development

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Set up database
python create_db.py

# Run server
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build
```

### Running Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py

# Run integration tests
pytest -m integration
```

**Test Coverage**: 85%+ across 169 test cases

---

## 🏗️ Project Structure

```
InterviewLens/
├── backend/
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   ├── core/             # Auth, database, config
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── utils/            # Utilities
│   ├── tests/                # Test suite (169 tests)
│   ├── docs/                 # Documentation
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── contexts/         # React contexts
│   │   ├── hooks/            # Custom hooks
│   │   ├── pages/            # Page components
│   │   ├── services/         # API client
│   │   └── App.tsx
│   ├── docs/                 # Documentation
│   └── package.json
├── videos/                   # Uploaded videos
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🐳 Docker Services

### Services Running

- **postgres** - PostgreSQL 15 database (port 5432)
- **backend** - FastAPI server (port 8000)
- **frontend** - React dev server (port 5173)

### Docker Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up --build

# Reset everything (WARNING: deletes data)
docker-compose down -v
```

---

## 🔧 Configuration

### Environment Variables

Key variables in `.env`:

```env
# Database
DATABASE_URL=postgresql://user:pass@db:5432/interviewlens

# JWT
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI Models
WHISPER_MODEL=base            # Options: tiny, base, small, medium, large
OLLAMA_MODEL=llama2           # Options: llama2, mistral, llama3, mixtral

# File Upload
MAX_UPLOAD_SIZE=104857600     # 100MB
```

### Model Selection

**Whisper Models** (Speech-to-Text):
- `tiny`: Fastest, lowest quality (39M)
- `base`: **Recommended** - Good balance (74M)
- `small`: Better quality, slower (244M)
- `medium`: High quality, slow (769M)
- `large`: Best quality, very slow (1550M)

**Ollama Models** (Feedback Generation):
- `llama2`: **Recommended** - 7B params, balanced
- `mistral`: Fast, good quality
- `llama3`: Improved reasoning, 8B params
- `mixtral`: Excellent quality, 26GB RAM required

---

## 📚 API Documentation

### Authentication Endpoints

```http
POST   /api/auth/register      # Create account
POST   /api/auth/login         # Login
GET    /api/auth/me            # Get profile
PUT    /api/auth/me            # Update profile
```

### Question Endpoints

```http
GET    /api/questions          # List questions (with filters)
GET    /api/questions/:id      # Get specific question
GET    /api/questions/random/one  # Get random question
POST   /api/questions          # Create question (admin)
```

### Submission Endpoints

```http
POST   /api/submissions/upload       # Upload video
GET    /api/submissions              # List submissions
GET    /api/submissions/:id          # Get submission
GET    /api/submissions/:id/processing-status  # Check status
DELETE /api/submissions/:id          # Delete submission
```

### Reports Endpoints

```http
GET    /api/reports/:id              # Get assessment
GET    /api/reports/:id/detailed     # Get with metrics
GET    /api/reports/submission/:id   # Get by submission
GET    /api/reports/history/list     # List all (with filters)
GET    /api/reports/statistics/summary  # User stats
GET    /api/reports/compare/:id1/:id2   # Compare assessments
```

### WebSocket

```
WS     /api/ws?token=JWT_TOKEN       # Real-time updates
```

**Interactive API Docs**: http://localhost:8000/docs

---

## 🔐 Security Features

- **JWT Authentication** with bcrypt password hashing
- **Role-based access control**
- **CORS protection**
- **Input validation** with Pydantic
- **SQL injection protection** via SQLAlchemy
- **File upload validation** (type, size, content)
- **Rate limiting** (future enhancement)

---

## ⚡ Performance

### Processing Times

- **Transcription**: 10-30s (depends on video length, Whisper model)
- **Speech Analysis**: 5-10s
- **Video Analysis**: 15-30s
- **AI Feedback**: 20-60s (depends on Ollama model)
- **Total**: 2-5 minutes average

### Hardware Requirements

**Minimum:**
- 4-core CPU
- 8GB RAM
- 20GB disk space

**Recommended:**
- 8-core CPU (or GPU for Whisper)
- 16GB RAM
- 50GB SSD
- Dedicated GPU (optional, speeds up Whisper 5-10x)

---

## 🐛 Troubleshooting

### Common Issues

**"Ollama connection failed"**
```bash
# Check Ollama is running
ollama serve

# Verify accessibility
curl http://localhost:11434/api/tags
```

**"Database connection error"**
```bash
# Check PostgreSQL is up
docker-compose ps postgres

# View logs
docker-compose logs postgres
```

**"Video upload fails"**
```bash
# Check file size limit
MAX_UPLOAD_SIZE=104857600  # in .env

# Check disk space
df -h
```

**"Processing stuck at transcription"**
```bash
# Whisper model may be downloading
# Check backend logs
docker-compose logs -f backend

# Pre-download model
docker-compose exec backend python -c "import whisper; whisper.load_model('base')"
```

**More troubleshooting**: See [DEPLOYMENT.md](./DEPLOYMENT.md)

---

## 📖 Documentation

### Additional Docs

- [DEPLOYMENT.md](./DEPLOYMENT.md) - Production deployment guide
- [backend/docs/testing.md](./backend/docs/testing.md) - Testing guide
- [backend/docs/](./backend/docs/) - API and service documentation
- [frontend/docs/](./frontend/docs/) - Frontend documentation

### Architecture Docs

- Database Schema
- Authentication Flow
- Processing Pipeline
- WebSocket Protocol
- AI Integration

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow existing code style (PEP 8 for Python, ESLint for TypeScript)
- Write tests for new features
- Update documentation
- Ensure all tests pass (`pytest`)
- Keep commits atomic and well-described

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

Built with these amazing open-source projects:

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://react.dev/) - Frontend library
- [Whisper](https://github.com/openai/whisper) - Speech recognition
- [spaCy](https://spacy.io/) - NLP library
- [Ollama](https://ollama.com/) - Local LLM runtime
- [OpenCV](https://opencv.org/) - Computer vision library
- [PostgreSQL](https://www.postgresql.org/) - Database
- [Tailwind CSS](https://tailwindcss.com/) - Styling

---

## 📧 Support

- **Issues**: [GitHub Issues](https://github.com/your-org/InterviewLens/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/InterviewLens/discussions)
- **Email**: support@your-domain.com

---

## 🗺️ Roadmap

### Planned Features

- [ ] Mobile app (React Native)
- [ ] Multiple language support
- [ ] Practice mode (no AI analysis)
- [ ] Team/organization features
- [ ] Interview scheduling
- [ ] Screen sharing for technical interviews
- [ ] Code editor integration
- [ ] Comparison with industry benchmarks
- [ ] Export reports to PDF
- [ ] Social sharing features

---

## ⭐ Star History

If you find InterviewLens useful, please consider giving it a star!

---

**Made with ❤️ by the InterviewLens Team**
