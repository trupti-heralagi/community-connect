# Community Connect

A Streamlit + SQLite community coordination prototype with four account roles:
- Receiver
- Donor
- Volunteer
- NGO / Blood Bank

## Features
- Separate food and blood donation offer flows
- Separate food and blood support request flows
- Interactive dashboard using live database counts
- Volunteer availability form
- Organisation profile submission (pending verification)
- Password hashing using PBKDF2-HMAC-SHA256
- Parameterised SQLite queries

## Run locally (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Open http://localhost:8501

## Important data and safety notes
- This is an educational prototype, not a production emergency service.
- No sample donors, organisations, blood stock, or food listings are fabricated. Listings appear only after users submit them.
- Blood listings represent willingness to be contacted, not confirmed availability or eligibility. All blood donation must be coordinated with a licensed blood bank or hospital.
- Food donors and receivers must arrange safe handling, collection and delivery responsibly.
- NGO / Blood Bank profiles are marked Pending and are not independently verified by this prototype.
- SQLite stores data in `community_connect.db`. Local filesystem persistence is not guaranteed on some cloud hosting platforms. Use a managed persistent database (e.g. PostgreSQL) before relying on cloud records.
- Do not enter real medical details or sensitive personal information in this demo.
- Add administrator verification, privacy notice, consent management, HTTPS, rate limiting, backups, audit logging, email/phone verification, and security testing before public production use.

## Suggested demo
1. Create a Receiver account and submit a food request.
2. Create a Donor account and submit a food offer.
3. Create another Donor account and submit a blood willingness-to-donate offer (do not represent it as blood stock).
4. Create a Volunteer account and save availability.
5. Create an NGO / Blood Bank account and submit an organisation profile.
6. Open Dashboard and show database-driven metrics.

All website interface content is in English.
