# LS Port

Book bikes, autos, tractor trolleys, harvesters and JCBs in villages, in Telugu, Hindi and English. FastAPI + PostgreSQL backend, React (Vite, TypeScript) frontend, phone-first.

Hosting on Azure and Neon with HTTPS: [docs/HOSTING.md](docs/HOSTING.md).

Privacy policy at `/privacy`, account deletion at `/delete-account`. Fill in the operator's contact details in `frontend/src/business.ts`.

Idea, analysis and plan: [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

## First-time setup

Needs Python 3.13, Node 20+ and PostgreSQL.

```
setup-db.cmd      (asks for your PostgreSQL password, creates the database and tables,
                   your admin login, and optionally demo vehicles)
run-all.cmd       then open http://localhost:5210
```

API pages (development only): http://localhost:8400/api/docs

**Demo logins** (development only, PIN `246810`): farmer `8000000001`; owners `9000000001` (7 seater), `9000000002` (trolley), `9000000003` (harvester). Demo rates are examples only.

## How it works

| Who | What they do |
|---|---|
| Customer | Registers, chooses a vehicle, date and time, sends a request, reads the start code to the driver |
| Owner (same login) | Adds vehicles in *My vehicles*, accepts jobs, shares location, enters hours or acres, records cash or UPI |
| Admin | *Office*: registers owners and vehicles, books for people who phone, accepts and completes jobs for owners without smartphones, sends waiting messages, approves vehicles, contacts and PIN reset, service charge dues, villages and percentages |

- Phone numbers are shown to the other side only after a booking is accepted.
- A vehicle cannot be accepted twice for the same date and time.
- **Travel and transport** are priced by road distance: km × the owner's rate, at least the minimum fare. The fare is fixed when booking. Farm machines are priced by the hour or acre.
- Road distance and place search come from OpenStreetMap's public servers, which are for light use. The chosen points are sent to them. Before a real launch, set `ROUTING_URL` and `GEOCODER_URL` to your own or a paid provider. If the road distance is unavailable, the straight line × 1.3 is used and marked approximate.
- An owner with ₹1000 or more pending cannot accept new jobs (`DUES_LIMIT` in `backend/.env`).

## Limits today

- **Location on a phone needs HTTPS.** It works on this PC at `localhost`, but not at `http://<PC address>:5210`. It is sent only while the booking is open on the owner's screen.
- **WhatsApp is manual until set up:** send from *Office > Messages*, or follow [docs/WHATSAPP.md](docs/WHATSAPP.md) for automatic sending.
- For an owner without a smartphone, the office can answer and finish jobs (*Office > Bookings > Act for the owner*), and can register the owner and vehicle (*Office > Add owner*). It can change their rate and close busy dates (*Office > Vehicles > Rate and dates*).
- Mobile numbers are not verified by SMS.
- No Android app yet. Location is sent only while the site is open.
- The Telugu and Hindi text needs a check by a native speaker.

## Change things

- **Database:** edit the module's `models.py` (list new tables in `backend/app/models.py`), then `alembic revision --autogenerate -m "..."` and `alembic upgrade head` in `backend`.
- **Text:** write English in `t('...')`, add a row in `frontend/src/i18n/translations.ts`. `npm run build` fails until nothing is missing.

## Test

Set `TEST_DATABASE_URL` to a disposable database whose name ends in `_test` (its schema is dropped), then `.venv\Scripts\python -m pytest` in `backend`.
