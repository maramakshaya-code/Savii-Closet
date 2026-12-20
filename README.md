# Savii Closet – Boutique Catalogue & Enquiry Platform

This is a new, clean Flask project for the Savii Closet customer catalogue and private admin area.

## What is implemented in this project
- Separate public customer website and private `/admin` area.
- Owner account creation through a one-time setup code (`flask --app app create-owner`).
- Admin login, password hashing, CSRF protection and role checks.
- Owner can create Partner Admin accounts. Partner Admins can manage the operational catalogue.
- Owner/Partner account username and password update with current-password verification.
- Public catalogue, categories, search, size/colour filters, sorting and individual dress pages.
- Multiple image upload per dress; first image becomes the main catalogue image.
- Customer enquiry form with name, phone, contact address (contact only), size, colour, quantity and optional message.
- Admin enquiry list and status management.
- Basic dashboard notification records, stock overview and activity log.
- Local wishlist foundation and product share action.
- Responsive burgundy / gold / ivory boutique design with subtle gold glow.

## Important feature scope (read before production)
The app is a working local foundation, not yet a fully production-integrated commerce platform.
- Live chat is not implemented yet.
- The assistant endpoint currently uses a safe catalogue-search fallback; it is not connected to a real AI model.
- WhatsApp Cloud API delivery is not implemented yet.
- Browser push notifications/service worker are not implemented yet (dashboard notification records are stored).
- Email delivery, Cloudinary image hosting, advanced staff permissions, full enquiry cart submission, per-image delete/main-image controls, password reset by email and production deployment hardening remain to be configured/implemented.
- The Owner setup is CLI-based in this build, not a public registration page. This avoids exposing owner registration to visitors.
- Partner accounts are created by the Owner; share initial credentials securely and have the partner change their password after first login.
- For production, use PostgreSQL, Cloudinary or another durable image store, HTTPS, a production WSGI server, backups, rate limiting, secure secrets and a WebSocket-capable host if adding live chat.

## Windows setup
Open PowerShell in the extracted project folder:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set a long random `FLASK_SECRET_KEY` and your own private `OWNER_SETUP_CODE`. Do not share either value. Keep the default local database setting for now.

Initialize tables and default categories:

```powershell
flask --app app init-db
```

Create the first Owner account:

```powershell
flask --app app create-owner
```

Enter the exact setup code from `.env` when prompted. The password prompt is hidden while typing; this is normal.

Run the website:

```powershell
python app.py
```

Open `http://127.0.0.1:5000` for customers.
Open `http://127.0.0.1:5000/admin/login` for authorised admins.

## Uploading dresses
Admin login → Products → Add dress. Fill details, select multiple photos in the file picker, and save. The first selected photo is used on the catalogue card; all uploaded photos appear in the dress gallery.

## Image limits
Accepted: JPG, JPEG, PNG, WebP. Maximum request size: 12 MB.

## Safety
Never commit `.env`, passwords, customer contact details, or uploaded customer/business data to GitHub.

## Savii AI Fashion Assistant (Telugu + English)

The customer site includes an Ask Savii widget with text chat, browser microphone input, and spoken replies. Chrome is recommended for microphone input. Telugu speech output depends on the voices installed on the visitor's device/browser.

To enable real AI answers, add an API key to your private `.env` file:

```env
OPENAI_API_KEY=your_private_api_key
OPENAI_MODEL=gpt-4o-mini
```

Restart Flask after editing `.env`. The key stays server-side. Without a key, the assistant provides limited catalogue matching, not full AI. API usage may incur charges. Never commit `.env` to GitHub.
