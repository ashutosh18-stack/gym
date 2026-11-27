# 🏋️ GymRetain AI (MuscleVault)

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0.0-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![scikit--learn](https://img.shields.io/badge/scikit--learn-1.4.0-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![MySQL](https://img.shields.io/badge/MySQL-XAMPP_Ready-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

**AI-Powered Gym Member Churn Prediction & Retention Management System**

GymRetain AI is a full-stack, enterprise-grade gym management web application engineered with **Flask**, **SQLAlchemy**, **MySQL (XAMPP-ready)**, **scikit-learn Machine Learning**, and a dark-mode responsive UI. It tackles fitness center membership dropouts through real-time predictive AI, automates attendance via anti-proxy GPS-geofenced QR codes, provides customized Indian nutritional meal planning, and streamlines gym accounting with automated GST-compliant PDF receipts and Excel reports.

---

## 📑 Table of Contents

- [⚡ Quick Start: 1-Click Setup (Windows)](#-quick-start-1-click-setup-windows)
- [🛠️ Manual Step-by-Step Installation (Win / Mac / Linux)](#️-manual-step-by-step-installation-win--mac--linux)
- [🔐 Default Login Credentials](#-default-login-credentials)
- [⚙️ Complete Environment Configuration (.env)](#️-complete-environment-configuration-env)
- [✨ Core Features & System Capabilities](#-core-features--system-capabilities)
  - [1. 🤖 AI Churn Prediction Engine](#1--ai-churn-prediction-engine)
  - [2. 📍 Geofenced Anti-Cheating QR Attendance](#2--geofenced-anti-cheating-qr-attendance)
  - [3. 🥗 Personalized Indian Diet & Macro Planner](#3--personalized-indian-diet--macro-planner)
  - [4. 💳 GST Billing, PDF Invoices & Excel Reports](#4--gst-billing-pdf-invoices--excel-reports)
  - [5. 👤 Member Self-Service Dashboard](#5--member-self-service-dashboard)
- [🗂️ Project Directory Structure](#️-project-directory-structure)
- [🧠 Machine Learning Pipeline Architecture](#-machine-learning-pipeline-architecture)
- [📊 System Architecture & Diagrams](#-system-architecture--diagrams)
- [🔧 Troubleshooting & FAQ](#-troubleshooting--faq)
- [📄 License](#-license)

---

## ⚡ Quick Start: 3 Essential 1-Click Files (Windows)

All routine operations on any Windows PC have been consolidated into **3 simple 1-click files**:

| File | Purpose | What it Does |
| :--- | :--- | :--- |
| **`setup.bat`** | **All-in-One Setup & Install** | Creates `venv`, installs `requirements.txt`, creates `.env`, downloads `cloudflared.exe`, sets up MySQL DB, and seeds 30 demo athletes with analytics. |
| **`start_live.bat`** | **Run Live (Cloudflare HTTPS) + Local** | Auto-starts MySQL, launches local server, creates free secure Cloudflare HTTPS URL for mobile cameras / remote devices, and opens browser. |
| **`start_local.bat`** | **Run Local Only** | Auto-starts MySQL, launches Flask locally at `http://localhost:5000`, and opens your default browser. |

> **First Time on any PC**: Double-click **`setup.bat`**.  
> **Daily Run (Live + Remote Mobile Access)**: Double-click **`start_live.bat`**.  
> **Daily Run (Local Only)**: Double-click **`start_local.bat`** (or `start.bat`).

---

## 🛠️ Manual Step-by-Step Installation (Win / Mac / Linux)

### Step 1: System Prerequisites
- **Python 3.11+**: [python.org/downloads](https://www.python.org/downloads/) *(Remember to check "Add Python to PATH" on Windows)*.
- **MySQL / XAMPP**: [apachefriends.org](https://www.apachefriends.org/) *(Ensure MySQL service is running on port 3306)*.
- **Git**: [git-scm.com](https://git-scm.com/)

### Step 2: Clone & Navigate to Repository
```bash
git clone https://github.com/ashutosh18-stack/gym.git
cd gym
```

### Step 3: Create & Activate Virtual Environment
```bash
# Windows (Command Prompt / PowerShell)
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables
Copy [.env.example](.env.example) to `.env` (or use the pre-configured [.env](.env) included in the repo):
```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Verify your database credentials in `.env`:
```env
DATABASE_URL=mysql+pymysql://root:@localhost:3306/gymretain_db
```
*(Default XAMPP uses user `root` with an empty password).*

### Step 6: Initialize Database & ML Weights
Run the automated database and model setup script:
```bash
python setup_database.py
```
*Alternatively, you can manually import [gymretain_db.sql](gymretain_db.sql) via phpMyAdmin (`http://localhost/phpmyadmin`).*

### Step 7: Launch Application
```bash
python run.py
```
Open your browser and visit: **[http://localhost:5000](http://localhost:5000)**

---

## 🔐 Default Login Credentials

The database comes pre-seeded with full operational test accounts:

| Portal | Email | Password | Role & Permissions |
|:---|:---|:---|:---|
| **Gym Admin / Manager** | `admin@gymretain.ai` | `admin123` | Complete Master Dashboard, AI Churn Risk Matrix, GPS QR Kiosk, Financial Audits, Excel/PDF exports, Member Management |
| **Demo Active Member** | `alex.j@email.com` | `member123` | Member Portal, GPS QR Scanner, Attendance Calendar, Indian Diet Generator, Invoices & Online Plan Renewal |
| **New Member Registration** | Self-Service | User Created | Visit `http://localhost:5000/auth/register` to register any new member |

---

## ⚙️ Complete Environment Configuration (.env)

The application reads configuration parameters from `.env`. Below is the complete parameter dictionary:

| Key | Default Value | Description |
|:---|:---|:---|
| `SECRET_KEY` | `musclevault-ai-super-secret-key-2024` | Cryptographic secret for session tokens, CSRF protection, and signed cookies. |
| `DATABASE_URL` | `mysql+pymysql://root:@localhost:3306/gymretain_db` | SQLAlchemy connection URI for XAMPP MySQL database. |
| `FLASK_APP` | `run.py` | Flask entry point file. |
| `FLASK_ENV` | `development` | Flask runtime environment (`development` or `production`). |
| `FLASK_DEBUG` | `1` | Enables live debug mode and auto-reload (`1` for true, `0` for false). |
| `PORT` | `5000` | Local web server listening port. |
| `GYM_NAME` | `MUSCLEVAULT FITNESS` | Gym business name displayed in navigation, headers, and invoices. |
| `GYM_TAGLINE` | `Elite Strength, Conditioning & AI Retention Intelligence` | Gym brand subtitle. |
| `GYM_ADDRESS` | `Vault Tower, Prime Sector 18, Cyber City 400001` | Physical gym location rendered on official GST tax invoices. |
| `GYM_PHONE` | `+91 98765 43210` | Business contact phone number. |
| `GYM_EMAIL` | `contact@musclevault.fit` | Official support and invoice sender email. |
| `GYM_GSTIN` | `27AABCM9876V1ZT` | Government GST Tax Identification Number for invoices. |
| `MAIL_SERVER` | `smtp.gmail.com` | SMTP host for email dispatch *(optional)*. |
| `MAIL_PORT` | `587` | SMTP port (TLS). |
| `MAIL_USE_TLS` | `True` | TLS encryption toggle for SMTP. |
| `MAIL_USERNAME` | `contact@musclevault.fit` | SMTP sender mailbox username *(optional)*. |
| `MAIL_PASSWORD` | `your-app-password` | SMTP application password *(optional)*. |

---

## ✨ Core Features & System Capabilities

### 1. 🤖 AI Churn Prediction Engine
- **Predictive Architecture**: Trained `RandomForestClassifier` scoring member activity indicators (days since last workout, 4-week trend drop-off rate, attendance goal adherence, subscription longevity, payment consistency).
- **Dynamic Risk Categorization**:
  - 🟢 **Low Risk (0 - 35%)**: Consistent attendance, high engagement.
  - 🟡 **Medium Risk (36 - 65%)**: Gradual attendance drop, missing 1-2 consecutive weeks.
  - 🔴 **High Risk (66 - 100%)**: Critical drop, zero check-ins in past 14+ days.
- **Explainable AI Reasoning**: Highlights human-readable causes for every prediction (e.g., *"Attended 0 sessions in the past 14 days"*, *"Visit frequency declined by 70% vs last month"*).
- **Proactive Retention Action**: Admins can issue personalized discount incentives (10%, 15%, 20% OFF) to the member's portal with 1 click before they drop out.

### 2. 📍 Geofenced Anti-Cheating QR Attendance
- **Rotating Kiosk Display**: Front-desk Kiosk screen dynamically regenerates cryptographically signed QR codes for Morning, Afternoon, and Evening sessions.
- **Anti-Proxy GPS Validation**: Member scans the kiosk QR via the mobile scanner. The browser retrieves high-accuracy GPS coordinates and validates the distance to the gym using the **Haversine formula**. If distance > 50 meters, the check-in is blocked.
- **Duplicate Prevention**: Limits check-ins to one valid session entry per gym slot per day.

### 3. 🥗 Personalized Indian Diet & Macro Planner
- **Scientifically Grounded**: Computes Basal Metabolic Rate (BMR) via the **Mifflin-St Jeor equation** and Total Daily Energy Expenditure (TDEE).
- **Goal Specific**: Formulates customized caloric targets and macro distributions for **Weight Loss**, **Muscle Gain**, and **Maintenance**.
- **Authentic Indian Diets**: Supports 4 distinct dietary preferences:
  - 🟢 Vegetarian (Paneer, Dal tadka, Curd, Sprouts, Oats, Roti, Brown rice)
  - 🍗 Non-Vegetarian (Boiled eggs, Grilled chicken breast, Fish curry, Brown rice)
  - 🥚 Eggetarian (Egg white bhurji, Whole eggs, Lentil soup, Peanut butter toast)
  - 🌿 Vegan (Tofu scramble, Soya chunks curry, Chickpeas, Quinoa, Mixed seeds)
- **PDF Export**: Generates a branded, printable PDF diet chart for members.

### 4. 💳 GST Billing, PDF Invoices & Excel Reports
- **Tax-Compliant Invoices**: Auto-generates GST tax invoices featuring Gym logo, GSTIN, HSN codes, SAC fees, and transaction breakdowns.
- **Excel Data Exporter**: Instant single-click `.xlsx` export of active member directories, financial revenues, and attendance logs.
- **Membership Expiry Tracker**: Flags memberships expiring in < 15 days with renewal alerts.

### 5. 👤 Member Self-Service Dashboard
- **Mobile QR Scanner**: Native in-browser camera scanning using HTML5 QR library.
- **Attendance History Calendar**: Visual log of workout consistency.
- **Online Plan Upgrades**: Instant renewal checkout with applied retention vouchers.
- **Digital Receipts**: One-click download of all historical payment receipts in PDF.

---

## 🗂️ Project Directory Structure

```
gymretain_ai/
├── app/                               # Main application package
│   ├── __init__.py                    # Flask application factory (create_app)
│   ├── config.py                      # Multi-environment configuration classes
│   ├── extensions.py                  # SQLAlchemy, LoginManager, CSRFProtect
│   ├── models.py                      # Database models (User, Plan, Attendance, Payment)
│   ├── admin/                         # Admin panel blueprints, forms & routes
│   │   ├── forms.py
│   │   ├── routes.py
│   │   └── __init__.py
│   ├── auth/                          # Authentication blueprints & controllers
│   │   ├── forms.py
│   │   ├── routes.py
│   │   └── __init__.py
│   ├── member/                        # Member portal blueprints & actions
│   │   ├── forms.py
│   │   ├── routes.py
│   │   └── __init__.py
│   ├── ml/                            # Machine Learning engine
│   │   ├── generate_dataset.py        # Synthetic training data generator
│   │   ├── train_model.py             # Scikit-learn Random Forest training pipeline
│   │   ├── predict.py                 # Real-time churn inference & reasoning engine
│   │   ├── model.pkl                  # Serialized trained model weights
│   │   ├── scaler.pkl                 # Feature standardizer
│   │   └── data/
│   │       └── synthetic_gym_data.csv # 700+ behavioral sample records
│   ├── services/                      # Business logic modules
│   │   ├── diet_service.py            # BMR, TDEE & macro calculations
│   │   ├── pdf_diet_service.py        # Diet plan PDF generation
│   │   ├── pdf_service.py             # GST invoice PDF generation
│   │   └── excel_service.py           # Excel (.xlsx) report generation
│   ├── utils/                         # Utilities & helpers
│   │   ├── attendance.py              # Attendance logic & session slots
│   │   ├── geofence.py                # Haversine distance GPS validation
│   │   └── db_check.py                # Database health & connection checks
│   ├── static/                        # Static assets
│   │   ├── css/style.css              # Custom responsive dark-theme stylesheet
│   │   ├── js/charts.js               # Chart.js analytics logic
│   │   ├── js/qrcode.min.js           # Kiosk QR generator
│   │   ├── js/html5-qrcode.min.js     # Browser camera QR scanner
│   │   └── img/                       # Brand logos & model importance charts
│   └── templates/                     # Jinja2 HTML templates
│       ├── base.html                  # Master layout with sidebar & navigation
│       ├── admin/                     # Admin views (dashboard, members, analytics, kiosk)
│       ├── member/                    # Member views (portal, scanner, diet, payments)
│       ├── auth/                      # Login & registration views
│       └── errors/                    # Error pages (403, 404, 500, db offline)
├── docs/                              # Project documentation & diagrams
│   └── diagrams/                      # DFD Context, DFD Detailed & ERD diagrams
├── migrations/                        # Alembic database migration environment
├── .env                               # Active environment configuration
├── .env.example                       # Environment variable template
├── .gitignore                         # Git exclusion rules
├── create_tables.py                   # Direct SQLAlchemy table creation script
├── gymretain_db.sql                   # Complete SQL database dump (schema + seed data)
├── requirements.txt                   # Production Python package dependencies
├── run.py                             # WSGI / Flask local development entry point
├── setup_database.py                  # Automated MySQL database & model initializer
├── setup.bat                          # One-click Windows setup batch script
├── start.bat                          # One-click Windows application launcher
├── GymRetain_AI_Complete_Project_Guide.pdf # In-depth project documentation manual
└── README.md                          # Comprehensive project documentation
```

---

## 🧠 Machine Learning Pipeline Architecture

The churn prediction pipeline operates on five primary behavioral features:

```
[Attendance Logs] + [Member Profiles] + [Payment History]
                      │
                      ▼
┌────────────────────────────────────────────────────────┐
│ Feature Extraction Pipeline (app/ml/predict.py)         │
│  1. days_since_last_visit  (Continuous integer)        │
│  2. visits_last_30_days    (Continuous integer)        │
│  3. visit_trend_ratio      (Recent 2 wks vs prior 2 wks)│
│  4. membership_tenure_days (Total duration as member)   │
│  5. goal_attendance_ratio  (Actual vs Target workouts) │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ StandardScaler Normalization (scaler.pkl)               │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ RandomForestClassifier Ensemble (model.pkl)            │
│  • n_estimators = 120                                  │
│  • max_depth = 8                                       │
│  • Output: [P(Active), P(Churn)]                       │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Churn Probability (%) & Explainable Reason Generator   │
└────────────────────────────────────────────────────────┘
```

To re-train the model on fresh data anytime:
```bash
python app/ml/train_model.py
```

---

## 📊 System Architecture & Diagrams

Comprehensive architectural diagrams are included in the [docs/diagrams/](docs/diagrams/) directory:

- **DFD Level 0 (Context Diagram)**: [`docs/diagrams/dfd_level0_context.png`](docs/diagrams/dfd_level0_context.png) — High-level boundary diagram showing interactions between Admin, Member, GPS Location Services, and the Core Platform.
- **DFD Level 1 (Detailed Data Flow)**: [`docs/diagrams/dfd_level1_detailed.png`](docs/diagrams/dfd_level1_detailed.png) — Sub-system data flows covering Attendance processing, Churn inference, Diet generation, and Invoicing.
- **Entity Relationship Diagram (ERD)**: [`docs/diagrams/erd_database_model.png`](docs/diagrams/erd_database_model.png) — Relational schema mapping Users, Membership Plans, Attendance Records, Diet Plans, Payments, and Discount Offers.
- **Master Composite Chart**: [`docs/diagrams/gymretain_ai_master_dfd_erd.png`](docs/diagrams/gymretain_ai_master_dfd_erd.png) — Unified architectural poster.

---

## 🔧 Troubleshooting & FAQ

### 1. `Can't connect to MySQL server on 'localhost:3306'`
- **Cause**: MySQL service in XAMPP is stopped or another service is occupying port 3306.
- **Solution**: 
  1. Open XAMPP Control Panel and verify MySQL is running.
  2. If port 3306 conflicts with an existing Windows MySQL service, stop `MySQL80` in `services.msc` or change the port in `.env` (e.g. `localhost:3307`).

### 2. `Access denied for user 'root'@'localhost'`
- **Cause**: Your local MySQL `root` user has a password set.
- **Solution**: Open [.env](.env) and update the `DATABASE_URL` line:
  ```env
  DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/gymretain_db
  ```

### 3. QR Camera Scanner says "NotAllowedError" or "Camera access denied"
- **Cause**: Modern web browsers require either `localhost` or an `HTTPS` connection to grant access to the device camera.
- **Solution**: Ensure you are accessing the app via `http://localhost:5000` (or `http://127.0.0.1:5000`), and allow camera permissions in browser site settings when prompted.

### 4. `Port 5000 is already in use`
- **Cause**: A previous Python process is still bound to port 5000.
- **Solution**: In PowerShell, terminate existing Python tasks:
  ```powershell
  Get-Process -Name python -ErrorAction SilentlyContinue | Stop-Process -Force
  ```
  Then launch again with `python run.py`.

---

## 📄 License

This software is released under the **MIT License**. You are free to use, modify, and distribute this codebase for academic, commercial, or personal fitness center applications.
