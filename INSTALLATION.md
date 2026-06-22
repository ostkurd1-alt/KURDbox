# KURDOST Installation & Usage Guide

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone or download the project:**
```bash
cd zkaisnae
```

2. **Create virtual environment:**
```bash
python -m venv .venv

# On Windows:
.venv\Scripts\activate

# On macOS/Linux:
source .venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Initialize database:**
```bash
python -c "from database import init_db; init_db()"
```

---

## 📖 Running the System

### Option 1: Start FastAPI Server Only

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Access:**
- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Option 2: Start GUI Application

```bash
python kurdost_key_store.py
```

The GUI will launch with a Tkinter window for managing API keys locally.

### Option 3: Run Both (in separate terminals)

**Terminal 1 - Start API:**
```bash
python -m uvicorn main:app --reload
```

**Terminal 2 - Start GUI:**
```bash
python kurdost_key_store.py
```

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests.py -v

# Run specific test
pytest tests.py::test_health_check -v

# Run with coverage
pytest tests.py --cov=. --cov-report=html
```

---

## 🔐 Authentication

### Get a Demo Token

```bash
# Using curl
curl -X POST http://localhost:8000/api/v1/auth/demo-token

# Response
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Use Token in Requests

```bash
TOKEN="your_token_here"

# Get providers
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/providers

# Send chat request
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3-8b-8192",
    "messages": [{"role": "user", "content": "Hello!"}],
    "strategy": "smart"
  }'
```

---

## 💻 Using Python Client

```python
from client import KurdostClient

# Initialize client
client = KurdostClient(base_url="http://localhost:8000")

# Get demo token
client.get_demo_token()

# List providers
providers = client.get_providers()
print(f"Providers: {len(providers)}")

# Send chat request
response = client.chat(
    model="llama3-8b-8192",
    messages=[{"role": "user", "content": "Hello world"}],
    strategy="smart"
)
print(f"Response: {response}")

# Get stats
stats = client.get_stats()
print(f"Success rate: {stats['success_rate']}%")

# Close client
client.close()
```

---

## 📊 API Endpoints

### Authentication
- `POST /api/v1/auth/login` - Login with credentials
- `POST /api/v1/auth/demo-token` - Get demo token
- `GET /api/v1/auth/me` - Get current user

### Providers Management
- `GET /api/v1/providers` - List all providers
- `POST /api/v1/providers` - Add new provider
- `GET /api/v1/providers/{id}` - Get provider details
- `PATCH /api/v1/providers/{id}` - Update provider
- `DELETE /api/v1/providers/{id}` - Delete provider
- `POST /api/v1/providers/{id}/enable` - Enable provider
- `POST /api/v1/providers/{id}/disable` - Disable provider

### Chat & Routing
- `POST /api/v1/chat` - Send chat request (with smart routing)

### Analytics
- `GET /api/v1/stats` - Get usage statistics
- `GET /api/v1/history` - Get request history
- `GET /api/v1/health` - Get system health

### Admin
- `POST /api/v1/admin/reset-quotas` - Reset daily quotas

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file (optional):
```
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
DATABASE_URL=sqlite:///./kurdost.db
LOG_LEVEL=INFO
```

### Database

SQLite database is created automatically at `kurdost.db` on first run.

To reset database:
```bash
# Remove the database file
rm kurdost.db

# Reinitialize
python -c "from database import init_db; init_db()"
```

---

## 🐛 Troubleshooting

### Port already in use
```bash
# Change port
python -m uvicorn main:app --port 8001
```

### Database locked error
```bash
# Kill all Python processes and restart
# Or delete kurdost.db and reinitialize
```

### Import errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### GUI not launching
```bash
# Make sure tkinter is installed
# On Ubuntu: sudo apt-get install python3-tk
# On macOS: Already included
# On Windows: Should be included with Python
```

---

## 📊 Monitoring & Logs

### View logs
```bash
# Real-time logs appear in console when running server
```

### Database queries
```bash
# Use SQLite CLI
sqlite3 kurdost.db

# View providers
SELECT * FROM providers;

# View usage history
SELECT * FROM usage_records ORDER BY timestamp DESC LIMIT 10;
```

---

## 🚀 Production Deployment

### 1. Security Updates

```python
# In auth.py - change SECRET_KEY
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "generate-random-key")
```

### 2. Use PostgreSQL instead of SQLite

```python
# In database.py
DATABASE_URL = "postgresql://user:password@localhost/kurdost"
```

### 3. Enable HTTPS

```bash
# Generate SSL certificate
openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365

# Run with SSL
python -m uvicorn main:app --ssl-keyfile=key.pem --ssl-certfile=cert.pem
```

### 4. Use production server

```bash
pip install gunicorn

gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
```

### 5. Set up Docker

```dockerfile
# Create Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 📞 Support

For issues or questions:
1. Check the logs in console
2. Review API docs at `/docs`
3. Check `PROJECT_STATUS_REPORT.md` for architecture details

---

**Version:** 2.0.0 (Full Stack)  
**Last Updated:** June 22, 2026
