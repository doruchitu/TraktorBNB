# 🚜 TraktorShare

Platformă web pentru închirierea utilajelor agricole între fermieri. Proprietarii își publică utilajele, iar ceilalți fermieri le pot rezerva online pentru perioada de care au nevoie.

**Aplicația:** https://traktorshare.vercel.app

> Proiect de licență. Numele inițial al proiectului a fost TraktorBNB, de aceea apare încă în numele repo-ului și în câteva configurări.

## Funcționalități

**Pentru clienți**
- căutarea și filtrarea utilajelor
- rezervare din calendar, cu zilele ocupate marcate
- evaluarea utilajului după aprobarea rezervării

**Pentru proprietari**
- publicarea utilajelor, cu imagine și perioadă de disponibilitate
- aprobarea sau respingerea cererilor primite

**Pentru ambele părți**
- model de contract PDF, generat din datele rezervării
- date de contact vizibile doar după aprobare
- aplicație instalabilă pe telefon (PWA)

## Regulile rezervărilor

| Status | Semnificație |
| --- | --- |
| `pending` | cerere trimisă, așteaptă răspunsul proprietarului |
| `approved` | aprobată; contactele și contractul devin disponibile |
| `rejected` | respinsă de proprietar |
| `cancelled` | anulată de client |
| `expired` | fără răspuns timp de 48 de ore sau după ce a trecut ziua de început |
| `completed` | aprobată, iar perioada de închiriere s-a încheiat |

- O rezervare are cel mult 30 de zile.
- Cererile `pending` și `approved` blochează zilele în calendar.
- La creare, rândul utilajului este blocat în baza de date (`SELECT ... FOR UPDATE`), astfel încât două cereri simultane să nu poată ocupa aceeași perioadă.

## Tehnologii

| Componentă | Tehnologie |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI, SQLAlchemy |
| Bază de date | PostgreSQL (Neon) |
| Autentificare | Firebase Authentication |
| Imagini | Cloudinary |
| Testare | pytest, Cypress, GitHub Actions |
| Găzduire | Render (API), Vercel (frontend) |

## Rulare locală

Ai nevoie de Python 3.11, Node.js 22 și o bază de date PostgreSQL.

```bash
git clone https://github.com/doruchitu/TraktorBNB.git
cd TraktorBNB
```

### Backend

Creează `backend/.env`:

```env
DATABASE_URL=postgresql://utilizator:parola@localhost:5432/traktorshare
FRONTEND_URLS=http://localhost:5173
```

Comenzile pentru Windows:

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

API-ul pornește la http://localhost:8000, iar documentația lui este la http://localhost:8000/docs.

### Frontend

Creează `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_CLOUDINARY_CLOUD_NAME=
VITE_CLOUDINARY_UPLOAD_PRESET=
```

```bash
cd frontend
npm install
npm run dev
```

Aplicația pornește la http://localhost:5173.

## Testare

Testele rulează automat în GitHub Actions la push în branch-ul `test` și la pull request spre `main`, pe o bază PostgreSQL temporară.

Testele de backend șterg și recreează tabelele, așa că folosesc doar baza din `TEST_DATABASE_URL`. Pornesc numai dacă numele ei se termină în `_test`:

```bash
cd backend
python -m pytest tests/ -v
```

Ele verifică, printre altele, regulile rezervărilor, validarea datelor, ascunderea contactelor și rezervările concurente.

## Structura proiectului

```
backend/
  main.py        configurarea aplicației, CORS și utilizatori
  auth.py        verificarea tokenurilor Firebase
  entities.py    tabelele din baza de date
  schemas.py     validarea datelor primite și trimise
  routers/       rutele API: utilaje, rezervări, contract, recenzii, contact, statistici
  tests/         testele de backend
frontend/
  src/pages/     paginile aplicației
  cypress/       testele de interfață
```

## Capturi de ecran

![Pagina de prezentare](./screenshots/LandingPage.png)
![Pagina principală](./screenshots/HomePage.png)
![Lista de utilaje](./screenshots/HomePage2.png)
![Adăugare utilaj](./screenshots/AddUtilaj.png)
