# Smart Personalized Product Recommendation System

> **"Not Just Recommendations. Intelligent Shopping That Evolves With You."**

An end-to-end, full-stack AI/ML shopping intelligence platform built with **React.js + Tailwind CSS**, **FastAPI**, **Scikit-learn / Pandas / NumPy**, **Natural Language Intent Extraction**, and **SQLite** (designed for seamless PostgreSQL migration via SQLAlchemy 2.0).

---

## Core Features

### 1. Live Learning Engine
- **Love It**, **Save for Later**, and **Skip (Not Interested)** buttons on every product card.
- Real-time updates to `user_preference_profiles` (category weights, attribute tag weights, occasion weights, and exponential moving average price affinity).
- Immediate re-ranking of recommendations — e.g., if a smartphone enthusiast starts loving gaming gear, the hybrid engine dynamically shifts toward gaming and mobile-gaming products.

### 2. Smart Matchmaker (NLP Shopping Search)
- Natural-language shopping search bar (e.g., `"College essentials under ₹1,500"`, `"Gaming setup accessories under ₹3,500"`).
- Extracts **budget constraints** (`under`, `below`, `between`, `around`, `k` suffix, `₹`), **occasions** (`college`, `gaming`, `office`, `travel`, `fitness`, `home`, `creator`, `gift`), **categories**, and **keywords**.
- Combines current shopping intent with historical preference profiles and filters strictly by budget.

### 3. Hybrid Recommendation Engine
- **Content-Based Filtering**: TF-IDF vectorization (`ngram_range=(1, 2)`) + Cosine Similarity over product titles, categories, brands, descriptions, tags, and occasions.
- **Collaborative Filtering**: User-User Cosine Similarity over the live user-item interaction matrix (`user_interactions`).
- **Cold-Start Solution**: Interactive onboarding requiring new anonymous users to pick at least 3 interests + popularity-weighted fallback that smoothly decays as interaction count grows.
- **Diversity Mechanism**: Maximal Marginal Relevance (MMR) re-ranking + soft category cap to prevent repetitive feeds.

### 4. Real-Time Evaluation Dashboard
- Computes **Precision@5**, **Recall@5**, and **Catalog Coverage** directly from actual SQLite `user_interactions` using an offline hold-out split.
- Compares the active **Hybrid Engine** against **Content-Based Only** and **Popularity Baseline** models.

---

## Project Structure

```text
strawberry/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI REST API & lifespan seeding
│   │   ├── config.py          # Environment & database configuration
│   │   ├── database.py        # SQLAlchemy engine & session (SQLite / PostgreSQL)
│   │   ├── models.py          # AnonymousUsers, Products, Interests, Interactions, Saved, Profiles
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── seed_data.py       # 36 realistic products + 24 synthetic anonymous users
│   │   ├── nlp_intent.py      # Natural-language budget, occasion & category extractor
│   │   ├── recommender.py     # Hybrid ML recommender + Live Learning Engine
│   │   └── evaluation.py      # Real Precision@5, Recall@5 & Catalog Coverage
│   ├── tests/
│   │   └── test_api.py        # End-to-end API & ML journey tests
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/client.js
    │   ├── components/
    │   │   ├── OnboardingModal.jsx
    │   │   ├── ProductCard.jsx
    │   │   ├── SmartMatchmakerBar.jsx
    │   │   ├── PreferenceProfilePanel.jsx
    │   │   └── EvaluationDashboard.jsx
    │   ├── App.jsx
    │   ├── index.css
    │   └── main.jsx
    ├── package.json
    ├── tailwind.config.js
    └── vite.config.js
```

---

## Setup & Execution

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**

### 1. Start the Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
The backend initializes `smart_shop.db` automatically on startup and exposes interactive API docs at `http://127.0.0.1:8000/docs`.

### 2. Start the Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Run Backend Automated Tests
```bash
cd backend
.venv\Scripts\pytest -v
```

### PostgreSQL Migration Note
To migrate from SQLite to PostgreSQL, set the `DATABASE_URL` environment variable in `backend/.env`:
```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/smart_shop
```
