# Epidigitalogy Modern

A modern security monitoring dashboard that replaces the legacy 2013-era ASP.NET application with a clean, scalable architecture.

## 🏗️ Architecture

- **Backend**: Python FastAPI with PostgreSQL
- **Frontend**: React + TypeScript with D3.js and Recharts
- **Data Sources**: Plugin architecture supporting Microsoft Defender and Bitdefender
- **Authentication**: JWT-based security
- **Visualization**: Modern charts and network graphs

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- PostgreSQL 12+

### 1. Database Setup

```bash
# Create database
createdb epidigitalogy

# Run migrations
psql epidigitalogy < backend/migrations/001_initial_schema.sql
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or Windows: venv\Scripts\activate

pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your database settings

# Start backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm start
```

### 4. Generate Demo Data

With the backend running, this adds 80 sample events through its API:

```bash
python generate_demo_data.py
```

## 📱 Access Points

- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

## 🔐 Demo Credentials

- **Username**: admin
- **Password**: admin

## 🎯 Features

### Dashboard
- Real-time security event monitoring
- Event statistics and charts
- Multi-source data visualization
- Network graph view of threats

### Events Management
- Comprehensive event filtering
- Severity-based organization
- Source system attribution
- Detailed threat information

### Host Management
- Unified host identification
- Cross-platform host mapping
- Agent status monitoring
- Search and filter capabilities

### Group Management
- Custom event grouping
- Role-based access control
- Department/location organization

## 🔌 Data Sources

### Microsoft Defender
- Windows Defender Antivirus events
- Real-time protection events
- Tamper protection monitoring
- Network protection events

### Bitdefender
- Advanced threat control events
- Anti-phishing protection
- Network intrusion detection
- Firewall events

## 🛠️ Development

### Project Structure

```
epidigitalogy-modern/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── models/         # Database models
│   │   ├── plugins/        # Data source plugins
│   │   └── services/       # Business logic
│   ├── migrations/         # Database migrations
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── App.tsx        # Main app
│   │   └── api.ts         # API client
│   └── package.json        # Node.js dependencies
└── docs/                   # Documentation
```

### Adding New Data Sources

1. Create a new plugin in `backend/app/plugins/`
2. Implement the `EventSourcePlugin` interface
3. Register the plugin in `manager.py`
4. Add configuration to `.env`

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 🚀 Deployment

### Production Build

1. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

2. **Frontend**:
   ```bash
   cd frontend
   npm run build
   # Serve the build/ directory with a web server
   ```

### Docker Deployment

```bash
# Build images
docker build -t epidigitalogy-backend ./backend
docker build -t epidigitalogy-frontend ./frontend

# Run with docker-compose
docker-compose up -d
```

## 🔧 Configuration

### Environment Variables

Create `.env` files in both backend and frontend directories:

**Backend (.env)**:
```
DATABASE_URL=postgresql://username:password@localhost/epidigitalogy
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

**Frontend (.env)**:
```
REACT_APP_API_URL=http://localhost:8000
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Original concept from the legacy epidigitalogy project
- Modern web technologies and best practices
- Security monitoring best practices

---

**Epidigitalogy Modern** - Bridging 11 years of evolution in security monitoring technology.