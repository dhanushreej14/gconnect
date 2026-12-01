# G Connect

Discover government exams, scholarships and schemes in India. Flask + MySQL + HTML/CSS/JS, with scikit-learn for recommendations.

## Features
- Sign up / log in (hashed passwords, CSRF-protected forms) and a profile: state, education level, course, institution, family income, optional interests.
- Opportunity list with search, type filter, deadlines and official links.
- **Eligibility check** (`logic.check_eligibility`): rule-based comparison of an opportunity's listed criteria (state, education level, course keywords, maximum income) with your profile. Results: *Meets listed criteria*, *Does not meet*, *Profile incomplete*, *No criteria listed*.
- **Recommendations** (`logic.recommend`): scikit-learn TF-IDF + cosine similarity between profile text and opportunity descriptions. Shown as "Text relevance %" in a different style from the eligibility badge, with an explanation on the page. Relevance never implies eligibility.
- "My list" to track saved/applied opportunities (self-reported; applications happen on official sites).
- Admin area to add, edit and delete opportunities and their criteria.

## Database
`users` → `student_profiles` (1:1) · `opportunities` → `eligibility_criteria` (1:many; one row per allowed value, several rows of one criterion mean "any of") · `applications` (user ↔ opportunity, unique pair). See `schema.sql`.

## Setup
Requires Python 3.10+ and MySQL 8 (or MariaDB 10.5+).

```bash
cd gconnect
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 1. Create the database, tables and sample data (as a MySQL admin user)
mysql -u root -p < schema.sql

# 2. Create a dedicated DB user
mysql -u root -p -e "CREATE USER 'gconnect'@'localhost' IDENTIFIED BY 'your-password'; GRANT ALL ON gconnect.* TO 'gconnect'@'localhost';"

# 3. Configure
cp .env.example .env              # edit SECRET_KEY and DB_PASSWORD

# 4. Create your first administrator
flask --app app create-admin

# 5. Run
flask --app app run --debug       # http://127.0.0.1:5000
```
Admins see an **Admin** link in the navigation bar (`/admin`).

## Notes
- The six seeded opportunities are **samples**: descriptions and criteria are simplified and have no deadlines. Check each official site and update them from the admin area.
- Production: use a WSGI server (e.g. `gunicorn app:app`), HTTPS, a strong `SECRET_KEY`, `SESSION_COOKIE_SECURE=True`, no debug mode, and add login rate limiting.
