# EventHub — Django event booking project

EventHub uses Django, PostgreSQL, Django ORM, server-rendered templates, Bootstrap, Django authentication, Django Admin, and Django REST Framework.

## Setup (Windows PowerShell)

1. Install Python and PostgreSQL. Create a PostgreSQL database (the database name is `eventhub` in the example configuration).
2. Create/activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in your PostgreSQL credentials and a secret key. Never commit `.env`.
5. Apply migrations and create an administrator:

   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. Start the server:

   ```powershell
   python manage.py runserver
   ```

Visit `/events/` for the website, `/admin/` for Django Admin, and `/api/` for the DRF API.

## Password reset

Password reset routes are included. With no SMTP credentials configured, Django prints reset emails to the runserver terminal (development mode). For email delivery, configure `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` in `.env`.

## Booking API

Authenticated users create a booking with `POST /api/booking/`, supplying `event`, `ticket_type`, and `quantity`. Stock is checked and decremented inside the atomic booking service with a row lock. Booking items cannot be independently created/edited/deleted; cancel the booking to restore stock.

## Project notes

- PostgreSQL remains configured intentionally.
- Existing migrations are included. Run `makemigrations` only if model definitions are changed further.
- This is a coursework/development setup; do not deploy with `DEBUG=True` or a development secret key.
