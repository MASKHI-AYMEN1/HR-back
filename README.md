# HR Management Backend

This is a FastAPI backend skeleton for the HR Management project.

## Features

- FastAPI application with CORS middleware
- Database connection via SQLAlchemy
- Environment variable configuration using `python-dotenv`
- Example user router with CRUD operations

## Setup

1. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # on Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
alembic revision --autogenerate -m "your message"
alembic upgrade head

3. Copy or modify the `.env` file for your settings.

4. Run the application using Uvicorn:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

The API root will be available at `http://localhost:8000`, and automatic docs at `/docs` or `/redoc`.
