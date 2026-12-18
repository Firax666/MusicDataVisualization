# Song t-SNE Explorer

Django REST backend + Vite frontend that visualizes songs as scatter plot.

## Requirements

- Python 3.10+
- Node.js 18+ and npm

## Backend (Django)

Run all commands from the `backend/` folder.

```bash
cd backend
```

### 1. Create database

Create database and provide credentials in .env file

### 2. Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (cmd)
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Apply migrations

```bash
python manage.py migrate
```

### 5. Populate the database

The `load_tsne_songs` management command reads specified file from `backend/data/` and loads it into the database:

```bash
python manage.py load_tsne_songs filename.csv
```

### 6. Start the server

```bash
python manage.py runserver
```

The API is now available at `http://localhost:8000`. Main endpoint:

```
GET http://localhost:8000/api/all_TSNE/
```

## Frontend (Vite + npm)

Run all commands from the `frontend/` folder, in a second terminal.

```bash
cd frontend
```

### 1. Install dependencies

```bash
npm install
```

### 2. Configure the API address

Create a `.env` and specify api credentials

```bash
cp .env.example .env
```

Contents:

```
VITE_API_BASE_URL=http://localhost:8000/api
```

Notes:

- The variable name must start with `VITE_`, otherwise Vite does not expose it to the browser.
- No trailing slash on the base URL.
- Restart the dev server after any change to `.env`.
- Do not put secrets in this file. Everything with `VITE_` is visible in the browser bundle.

### 3. Start the dev server

```bash
npm run dev
```

The app opens at `http://localhost:5173`.
