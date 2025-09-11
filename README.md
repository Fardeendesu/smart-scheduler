# Hackathon Timetable Scheduler & Prediction API

## Overview

This project is a backend API built with FastAPI that manages timetable scheduling, fallback handling, substitution logic, and load predictions for teachers and sections. It is designed to efficiently generate and manage school schedules while providing predictive insights.

---

## Features

- **Scheduler Engine**: Automatically generates timetables based on available data.
- **Fallback Handler**: Manages scheduling fallback logic in case of failures.
- **Substitution Logic**: Handles teacher or subject substitutions dynamically.
- **Prediction Engine**: Predicts teacher and section workloads to optimize scheduling.
- **API Endpoints**: Exposes a clean, modular REST API to trigger scheduling, substitutions, and predictions.
- **Database Integration**: Uses SQLAlchemy ORM with Pydantic schemas for data validation.
- **Robust Logging**: Centralized logging for easier debugging and monitoring.
- **CORS Enabled**: Securely allows frontend applications to interact with the backend.
- **Configurable**: Environment-based settings via Pydantic for easy deployment and testing.

---

## Tech Stack

- Python 3.10+
- FastAPI
- SQLAlchemy
- Pydantic
- Uvicorn (ASGI server)
- PostgreSQL / SQLite (or your preferred RDBMS)
- Docker (optional, for containerization)

---

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- Database (PostgreSQL recommended, SQLite supported for testing)

### Installation

1. Clone the repo:
    ```bash
    git clone https://github.com/yourusername/hackathon-timetable.git
    cd hackathon-timetable
    ```

2. Create and activate a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3. Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4. Configure environment variables:

    Create a `.env` file at the root:
    ```
    APP_NAME=Hackathon Timetable API
    DEBUG=True
    FRONTEND_URL=http://localhost:3000
    DATABASE_URL=postgresql://user:password@localhost:5432/timetable_db
    ```

5. Initialize the database:

    The app initializes tables automatically on startup. Make sure your database is accessible.

### Running the API

```bash
uvicorn main:app --reload
