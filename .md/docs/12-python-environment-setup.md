# Python Environment & Dependency Management với UV

## 1. Tại Sao Dùng UV?

**uv** là Python package và project manager cực kỳ nhanh, được viết bằng Rust, thay thế cho pip, pip-tools, pipenv, poetry.

### So Sánh Performance

| Tool | Install Time | Resolve Time |
|------|-------------|--------------|
| **uv** | ~0.5s | ~0.1s |
| pip | ~30s | ~10s |
| poetry | ~45s | ~15s |
| pipenv | ~60s | ~20s |

**Lợi ích:**
- ⚡ **10-100x nhanh hơn** pip
- 🔒 **Lock file** deterministic (giống poetry)
- 🐍 **Python version management** built-in
- 📦 **Workspace support** cho monorepo
- 🎯 **Compatible** với pip/requirements.txt
- 🚀 **Zero config** cần thiết

---

## 2. Installation

### 2.1. Cài Đặt UV

**Linux / macOS:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell):**
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Hoặc dùng pip:**
```bash
pip install uv
```

**Verify installation:**
```bash
uv --version
# uv 0.1.x
```

### 2.2. Cài Đặt Python Version

UV có thể quản lý Python versions:

```bash
# List available Python versions
uv python list

# Install Python 3.11
uv python install 3.11

# Install Python 3.12
uv python install 3.12

# Set default Python
uv python pin 3.11
```

---

## 3. Project Setup với UV

### 3.1. Initialize Project

```bash
# Tạo project mới
uv init my-service
cd my-service

# Hoặc init trong existing folder
cd services/order
uv init
```

### 3.2. Cấu Trúc Project với UV

```
services/order/
├── .python-version          # Python version (3.11)
├── pyproject.toml           # Project metadata & dependencies
├── uv.lock                  # Lock file (giống poetry.lock)
├── .venv/                   # Virtual environment
├── src/
│   └── order_service/
│       ├── __init__.py
│       └── main.py
├── tests/
│   └── test_main.py
└── README.md
```

### 3.3. pyproject.toml

```toml
# services/order/pyproject.toml
[project]
name = "order-service"
version = "0.1.0"
description = "Order management microservice"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.104.1",
    "uvicorn[standard]>=0.24.0",
    "sqlalchemy>=2.0.23",
    "asyncpg>=0.29.0",
    "alembic>=1.12.1",
    "redis[hiredis]>=5.0.1",
    "pika>=1.3.2",
    "pyjwt>=2.8.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "httpx>=0.25.2",
    "grpcio>=1.60.0",
    "grpcio-tools>=1.60.0",
    "opentelemetry-api>=1.21.0",
    "opentelemetry-sdk>=1.21.0",
    "opentelemetry-instrumentation-fastapi>=0.42b0",
    "opentelemetry-exporter-jaeger>=1.21.0",
    "prometheus-client>=0.19.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.3",
    "pytest-asyncio>=0.21.1",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "black>=23.12.0",
    "flake8>=6.1.0",
    "mypy>=1.7.1",
    "isort>=5.13.2",
]

[tool.uv]
dev-dependencies = [
    "pytest>=7.4.3",
    "pytest-asyncio>=0.21.1",
    "pytest-cov>=4.1.0",
]

[tool.black]
line-length = 100
target-version = ['py311']

[tool.isort]
profile = "black"
line_length = 100

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --cov=src --cov-report=term-missing"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

---

## 4. Dependency Management

### 4.1. Add Dependencies

```bash
# Add dependency
uv add fastapi

# Add with version constraint
uv add "fastapi>=0.104.1"

# Add multiple
uv add fastapi uvicorn sqlalchemy

# Add dev dependency
uv add --dev pytest pytest-asyncio

# Add optional dependency
uv add --optional dev black flake8 mypy
```

### 4.2. Remove Dependencies

```bash
# Remove dependency
uv remove fastapi

# Remove dev dependency
uv remove --dev pytest
```

### 4.3. Update Dependencies

```bash
# Update all dependencies
uv lock --upgrade

# Update specific package
uv lock --upgrade-package fastapi

# Sync installed packages with lock file
uv sync
```

### 4.4. Install Dependencies

```bash
# Install all dependencies (production)
uv sync

# Install with dev dependencies
uv sync --all-extras

# Install from lock file (deterministic)
uv sync --frozen

# Install only production deps (for Docker)
uv sync --no-dev
```

---

## 5. Virtual Environment Management

### 5.1. Create & Activate Virtual Environment

UV tự động tạo và quản lý venv:

```bash
# UV tự động tạo .venv khi run commands
uv sync

# Manual venv creation
uv venv

# Activate venv (nếu cần manual)
# Linux/macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate

# Deactivate
deactivate
```

### 5.2. Run Commands trong Virtual Environment

```bash
# UV tự động dùng venv, không cần activate
uv run python main.py

# Run FastAPI app
uv run uvicorn main:app --reload

# Run tests
uv run pytest

# Run scripts
uv run python scripts/seed_data.py

# Run with specific Python version
uv run --python 3.11 python main.py
```

---

## 6. Workflow với UV

### 6.1. Development Workflow

```bash
# 1. Clone project
git clone https://github.com/yourorg/ecommerce-microservices.git
cd ecommerce-microservices/services/order

# 2. Install Python version
uv python install 3.11

# 3. Create venv & install dependencies
uv sync --all-extras

# 4. Run development server
uv run uvicorn main:app --reload --port 8004

# 5. Run tests
uv run pytest

# 6. Format code
uv run black .
uv run isort .

# 7. Type check
uv run mypy .

# 8. Run linter
uv run flake8 .
```

### 6.2. Adding New Feature

```bash
# 1. Create feature branch
git checkout -b feature/new-endpoint

# 2. Add dependency if needed
uv add new-package

# 3. Develop & test
uv run pytest tests/test_new_feature.py

# 4. Commit (lock file auto-updated)
git add pyproject.toml uv.lock
git commit -m "feat: add new feature"
```

### 6.3. Update Dependencies

```bash
# Check outdated packages
uv pip list --outdated

# Update all
uv lock --upgrade

# Update specific package
uv lock --upgrade-package sqlalchemy

# Test after update
uv run pytest

# Commit if tests pass
git add uv.lock
git commit -m "chore: update dependencies"
```

---

## 7. Docker Integration

### 7.1. Dockerfile với UV

```dockerfile
# services/order/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set environment variables
ENV UV_SYSTEM_PYTHON=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies (production only, no dev)
RUN uv sync --frozen --no-dev

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose ports
EXPOSE 8004 50054

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

# Run application
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8004"]
```

### 7.2. Multi-stage Build (Optimized)

```dockerfile
# services/order/Dockerfile.optimized
# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Create venv and install deps
RUN uv venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
RUN uv sync --frozen --no-dev

# Stage 2: Runtime
FROM python:3.11-slim

WORKDIR /app

# Copy venv from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY . .

# Set PATH
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8004 50054

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8004"]
```

### 7.3. Docker Compose với UV

```yaml
# docker-compose.yml
services:
  order-service:
    build:
      context: ./services/order
      dockerfile: Dockerfile
    container_name: order-service
    environment:
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-order:5432/order_db
      - REDIS_URL=redis://:redispass123@redis:6379/3
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
    ports:
      - "8004:8004"
      - "50054:50054"
    depends_on:
      - postgres-order
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped
```

---

## 8. CI/CD Integration

### 8.1. GitHub Actions với UV

```yaml
# .github/workflows/test.yml
name: Test with UV

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Install uv
        uses: astral-sh/setup-uv@v2
        with:
          version: "latest"
      
      - name: Set up Python ${{ matrix.python-version }}
        run: uv python install ${{ matrix.python-version }}
      
      - name: Install dependencies
        run: uv sync --all-extras
      
      - name: Run linters
        run: |
          uv run black --check .
          uv run isort --check .
          uv run flake8 .
          uv run mypy .
      
      - name: Run tests
        run: uv run pytest --cov --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml
```

### 8.2. Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: black
        name: black
        entry: uv run black
        language: system
        types: [python]
      
      - id: isort
        name: isort
        entry: uv run isort
        language: system
        types: [python]
      
      - id: flake8
        name: flake8
        entry: uv run flake8
        language: system
        types: [python]
      
      - id: mypy
        name: mypy
        entry: uv run mypy
        language: system
        types: [python]
      
      - id: pytest
        name: pytest
        entry: uv run pytest
        language: system
        pass_filenames: false
        always_run: true
```

Install pre-commit:
```bash
uv add --dev pre-commit
uv run pre-commit install
```

---

## 9. Monorepo Setup (Optional)

Nếu muốn quản lý tất cả services trong một workspace:

### 9.1. Root pyproject.toml

```toml
# pyproject.toml (root)
[tool.uv.workspace]
members = [
    "services/auth",
    "services/user",
    "services/product",
    "services/order",
    "services/cart",
    "services/payment",
    "services/inventory",
    "services/notification",
    "services/review",
    "common",
]

[tool.uv]
dev-dependencies = [
    "pytest>=7.4.3",
    "pytest-asyncio>=0.21.1",
    "pytest-cov>=4.1.0",
    "black>=23.12.0",
    "flake8>=6.1.0",
    "mypy>=1.7.1",
    "isort>=5.13.2",
]
```

### 9.2. Common Library as Package

```toml
# common/pyproject.toml
[project]
name = "ecommerce-common"
version = "0.1.0"
description = "Shared utilities for ecommerce microservices"
requires-python = ">=3.11"
dependencies = [
    "redis>=5.0.1",
    "pika>=1.3.2",
    "prometheus-client>=0.19.0",
    "opentelemetry-api>=1.21.0",
]
```

### 9.3. Service References Common

```toml
# services/order/pyproject.toml
[project]
name = "order-service"
version = "0.1.0"
dependencies = [
    "ecommerce-common",  # References workspace member
    "fastapi>=0.104.1",
    # ... other deps
]
```

### 9.4. Install Entire Workspace

```bash
# From root directory
uv sync

# Install specific service
cd services/order
uv sync

# Run command from root for specific service
uv run --directory services/order uvicorn main:app --reload
```

---

## 10. Migration từ pip/requirements.txt

### 10.1. Convert requirements.txt → pyproject.toml

```bash
# Từ existing project với requirements.txt
cd services/order

# UV tự động detect và convert
uv init

# Hoặc manual add từ requirements.txt
cat requirements.txt | xargs uv add

# Generate lock file
uv lock
```

### 10.2. Convert từ Poetry

```bash
# UV compatible với pyproject.toml của Poetry
cd services/order

# Chỉ cần install
uv sync

# Lock dependencies
uv lock
```

---

## 11. Best Practices

### 11.1. Dependency Management

✅ **DO:**
- Commit cả `pyproject.toml` và `uv.lock` vào Git
- Update dependencies thường xuyên (weekly/monthly)
- Test sau khi update dependencies
- Use version constraints (`>=`, `<`, `~=`)
- Pin critical dependencies cho stability

❌ **DON'T:**
- Không commit `.venv/` folder
- Không modify `uv.lock` manually
- Không skip lock file updates
- Không mix pip và uv trong cùng project

### 11.2. Project Structure

```
services/order/
├── .python-version      ← Python version
├── pyproject.toml       ← Dependencies & config
├── uv.lock             ← Lock file (commit this!)
├── .venv/              ← Virtual env (gitignore)
├── .env                ← Environment vars (gitignore)
├── .env.example        ← Template (commit)
├── src/                ← Source code
├── tests/              ← Tests
└── README.md           ← Documentation
```

### 11.3. .gitignore

```gitignore
# Virtual environment
.venv/
venv/
env/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# Environment
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# Testing
.coverage
htmlcov/
.pytest_cache/

# Build
dist/
build/
*.egg-info/
```

### 11.4. Environment Variables

```bash
# .env.example
# Service
SERVICE_NAME=order-service
PORT=8004

# Database
DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/order_db

# Redis
REDIS_URL=redis://:redispass123@localhost:6379/3

# RabbitMQ
RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@localhost:5672/

# Security
JWT_SECRET_KEY=your-secret-key-here
```

---

## 12. Troubleshooting

### 12.1. Common Issues

**Issue: UV command not found**
```bash
# Solution: Add to PATH
export PATH="$HOME/.cargo/bin:$PATH"

# Or reinstall
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Issue: Python version not found**
```bash
# Install specific version
uv python install 3.11

# Or use system Python
uv venv --python python3.11
```

**Issue: Lock file out of sync**
```bash
# Regenerate lock file
uv lock

# Or sync from lock file
uv sync --frozen
```

**Issue: Dependency conflict**
```bash
# Show dependency tree
uv pip tree

# Force update
uv lock --upgrade
```

### 12.2. Performance Tips

```bash
# Use cache (default)
# UV caches downloads automatically

# Parallel installs (default)
# UV installs packages in parallel

# Offline mode
uv sync --offline

# Use system Python (faster)
export UV_SYSTEM_PYTHON=1
```

---

## 13. Summary

### UV Commands Quick Reference

```bash
# Project setup
uv init                    # Initialize project
uv python install 3.11     # Install Python version
uv venv                    # Create virtual environment

# Dependency management
uv add package             # Add dependency
uv add --dev package       # Add dev dependency
uv remove package          # Remove dependency
uv lock                    # Generate lock file
uv sync                    # Install from lock file
uv sync --all-extras       # Install with dev deps

# Running commands
uv run python main.py      # Run Python script
uv run pytest             # Run tests
uv run uvicorn main:app   # Run FastAPI app

# Updates
uv lock --upgrade         # Update all dependencies
uv pip list --outdated    # Check outdated packages
```

### Comparison: pip vs UV

| Feature | pip | UV |
|---------|-----|-----|
| Install speed | ~30s | **~0.5s** ⚡ |
| Lock file | ❌ No | ✅ Yes |
| Python management | ❌ No | ✅ Yes |
| Workspace support | ❌ No | ✅ Yes |
| Parallel installs | ❌ No | ✅ Yes |
| Cache | Basic | **Advanced** |

### Benefits for Microservices

✅ **Fast builds**: Docker images build 10x faster  
✅ **Reproducible**: Lock file ensures consistency  
✅ **Monorepo support**: Manage multiple services easily  
✅ **Better DX**: Developer experience improved  
✅ **CI/CD friendly**: Faster pipeline execution  

---

**Recommended**: Use UV for all new Python projects in this microservices architecture! 🚀

