# Savii Closet 👗

### FASHION • STYLE • YOU

Savii Closet is a modern online dress catalogue designed for a women's fashion boutique. It helps customers explore available collections, discover their favourite styles, and send product enquiries easily.

## ✨ Features

### Customer Experience
- Browse available dresses and collections.
- Explore products by category.
- View dress images, prices, sizes and colours.
- Search and discover dresses.
- Add dresses to your wishlist.
- Share dress details.
- Send product enquiries.
- Chat with the Savii fashion assistant.

### Admin Dashboard
- Secure admin login.
- Add, edit and delete dresses.
- Upload multiple product images.
- Manage prices, sizes, colours and stock.
- Mark products as sold out.
- View and manage customer enquiries.
- Manage boutique catalogue information.

## 🛠️ Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- HTML5
- CSS3
- JavaScript
- SQLite

## 🚀 Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/maramakshaya-code/Savii-Closet.git
```

### 2. Open the project folder

```bash
cd Savii-Closet
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file using `.env.example` as a reference. Configure your own secret key and required settings.

### 7. Initialize the database

```bash
flask --app app init-db
```

### 8. Start the application

```bash
python app.py
```

Open your browser:

`http://127.0.0.1:5000`

## 🔐 Security

- Environment secrets are excluded from Git.
- Database files are excluded from Git.
- Admin access is protected.
- Never upload your real `.env` file or private credentials.

## 💳 Payment Information

Savii Closet is designed as a product catalogue and enquiry platform. It does not include online payments or checkout.

## 📁 Project Structure

```text
Savii-Closet/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── instance/
├── static/
│   ├── css/
│   ├── images/
│   ├── js/
│   └── uploads/
└── templates/
    ├── admin/
    ├── _product_card.html
    ├── base.html
    ├── home.html
    ├── dresses.html
    ├── dress_detail.html
    └── wishlist.html
```

## 👑 About

Savii Closet brings fashion collections and boutique shopping enquiries together in one convenient online experience.

**FASHION • STYLE • YOU**

---

© Savii Closet. All rights reserved.
