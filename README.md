# 🏋️ GymRetain AI (MuscleVault)

**AI-Powered Gym Member Churn Prediction & Retention Management System**

GymRetain AI is a full-stack gym management web application built with **Flask**, **SQLAlchemy**, **XAMPP MySQL**, **scikit-learn**, and modern dark-themed responsive UI. It automates attendance tracking using GPS-geofenced QR codes, uses Machine Learning to predict members at risk of quitting (churning), sends automated retention discount offers, generates personalized Indian diet plans, and issues GST-compliant PDF receipts.

---

## ⚡ Quick Start: How to Setup & Run on Another PC

### Method 1: Automated 1-Click Setup (Recommended for Windows)

If you have copied or cloned this folder to a new computer:

1. **Start XAMPP**:
   - Open **XAMPP Control Panel**.
   - Click **Start** next to **MySQL** (ensure it shows port `3306`).
2. **Double-click `setup.bat`**:
   - Simply double-click [setup.bat](file:///f:/ashutosh_projects/clothing%20brand/aigym/gymretain_ai/setup.bat) in the project root folder.
   - It will automatically:
     - Detect Python 3.11+.
     - Create `.env` file pre-configured for XAMPP.
     - Create a Python virtual environment (`venv`).
     - Install all required packages from `requirements.txt`.
     - Connect to XAMPP MySQL, create `gymretain_db`, and import all tables + demo data from `gymretain_db.sql`.
     - Verify and initialize the Random Forest AI model.
     - Launch the application on `http://localhost:5000`.

To start the app anytime later, just double-click **`start.bat`**!

---

### Method 2: Manual Step-by-Step Setup (Windows / macOS / Linux)

Follow these exact steps if you prefer setting up manually or if you are on Mac/Linux:

#### Step 1: Prerequisites
- **Python 3.11 or higher**: Download from [python.org](https://www.python.org/downloads/) *(Ensure "Add Python to PATH" is checked during install)*.
- **XAMPP**: Download from [apachefriends.org](https://www.apachefriends.org/) and start the MySQL module.

#### Step 2: Open Terminal / PowerShell
Navigate into the project root directory:
```bash
cd gymretain_ai
```

#### Step 3: Create & Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

#### Step 4: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### Step 5: Configure Environment Variables
Copy the example environment file:
```bash
# Windows
copy .env.example .env

# Mac / Linux
cp .env.example .env
```

Verify that `.env` contains your MySQL credentials:
```env
SECRET_KEY=musclevault-ai-super-secret-key-2024-change-in-production
DATABASE_URL=mysql+pymysql://root:@localhost:3306/gymretain_db

FLASK_APP=run.py
FLASK_ENV=development
FLASK_DEBUG=1

# MuscleVault Gym Branding & Settings
GYM_NAME=MUSCLEVAULT FITNESS
GYM_TAGLINE=Elite Strength, Conditioning & AI Retention Intelligence
GYM_ADDRESS=Vault Tower, Prime Sector 18, Cyber City 400001
GYM_PHONE=+91 98765 43210
GYM_EMAIL=contact@musclevault.fit
GYM_GSTIN=27AABCM9876V1ZT
```
*(Note: Default XAMPP MySQL has username `root` and NO password).*

#### Step 6: Setup Database & Initial Data
You have two easy ways to set up the database in XAMPP:

**Option A (Automated Python Script - Recommended):**
```bash
python setup_database.py
```
This automatically connects to XAMPP, creates `gymretain_db`, loads `gymretain_db.sql`, sets up the default Admin account, and verifies the ML models.

**Option B (Via phpMyAdmin Web Interface):**
1. Open your browser and go to `http://localhost/phpmyadmin`.
2. Click **New** on the left sidebar, name the database `gymretain_db`, and select collation `utf8mb4_unicode_ci`.
3. Click the **Import** tab at the top.
4. Click **Choose File** and select `gymretain_db.sql` from the project folder.
5. Click **Import** at the bottom.

#### Step 7: Run the Application
```bash
python run.py
```
Open your browser and visit: **[http://localhost:5000](http://localhost:5000)**

---

## 🔐 Default Login Credentials

| Role | Email | Password | Access Capabilities |
|---|---|---|---|
| **Admin** | `admin@gymretain.ai` | `admin123` | Master KPI Dashboard, Churn Risk Alerts, Geofenced QR Kiosk, Financial Audits, Excel/PDF Exports, Member CRUD |
| **Demo Member** | `alex.j@email.com` | `member123` | Member Dashboard, Mobile QR Scanner, Attendance Calendar, Indian Diet Plan, Online Renewal Checkout |

*(You can also register a new member anytime at `http://localhost:5000/auth/register`)*

---

## ✨ Core Features & Highlights

### 1. 🤖 AI-Powered Member Churn Prediction
- **Algorithm**: scikit-learn `RandomForestClassifier` trained on 700+ behavioral gym attendance patterns.
- **Real-Time Prediction Engine**: Analyzes days since last visit, 4-week visit trend drop-off, subscription tenure, missed payments, and visit goal percentage.
- **Explainable AI**: Assigns a **0–100% Churn Probability** and generates human-readable reasons (e.g., *"Zero check-ins in last 14 days"*, *"Visit frequency dropped by 65%"*).
- **One-Click Retention**: Admins can issue discount vouchers (10%, 15%, 20% OFF) directly to at-risk members before they quit.

### 2. 📍 Anti-Cheating Geofenced QR Code Attendance
- **Rotating Session QR Codes**: Front-desk Kiosk screen dynamically generates secure QR tokens for Morning, Afternoon, and Evening workouts.
- **GPS Distance Validation**: Member's phone camera scans the QR code; the app calculates the distance between the phone GPS and the gym coordinates using the **Haversine formula**. If distance > 50 meters, check-in is rejected!

### 3. 🥗 Personalized Indian Diet & Nutrition Planner
- Calculates exact **BMR**, **TDEE**, and macro splits (Protein, Carbs, Fats, Water intake) based on age, gender, height, weight, activity level, and goal (Weight Loss, Muscle Gain, Maintenance).
- Generates realistic Indian meal plans for **Vegetarian**, **Non-Vegetarian**, **Eggetarian**, and **Vegan** diets (Paneer bhurji, Soya chunks, Dal tadka, Roti, Chicken breast, Brown rice, Sprouts salad).
- One-click **PDF Diet Chart Export**.

### 4. 💳 Billing, Receipts & Reports
- Automated 15-day early renewal reminders.
- **GST Tax Invoice Generator**: Clean PDF receipt download with Gym Logo, Member Name, GSTIN, and transaction details.
- **Excel Exporter**: Instant `.xlsx` download of active members, revenue reports, and attendance records.

---

## 🗂️ Project Directory Structure

```
gymretain_ai/
├── app/
│   ├── __init__.py            # Flask app factory (create_app)
│   ├── config.py              # Environment configuration classes
│   ├── extensions.py          # SQLAlchemy, LoginManager, CSRFProtect
│   ├── models.py              # Unified database models (User, Plans, Attendance, Payments)
│   ├── admin/                 # Gym Admin panel controllers & forms
│   ├── member/                # Member self-service portal & QR scanner
│   ├── auth/                  # Authentication (Login, Register, Logout)
│   ├── ml/                    # Machine Learning brain
│   │   ├── generate_dataset.py# Synthetic dataset generator
│   │   ├── train_model.py     # Model training script
│   │   ├── predict.py         # Real-time churn inference engine
│   │   ├── model.pkl          # Serialized Random Forest weights
│   │   ├── scaler.pkl         # Feature standardizer
│   │   └── data/              # CSV training dataset
│   ├── services/              # Diet calculation, PDF invoicing, Excel export
│   ├── utils/                 # Geofence math, MySQL connection checks
│   ├── templates/             # Jinja2 HTML templates (Dark Gym Theme)
│   └── static/                # CSS styling, Chart.js, QR camera scripts
├── docs/                      # DFD Level 0, Level 1, ERD architecture diagrams
├── .env                       # Active environment variables
├── .env.example               # Template environment configuration
├── create_tables.py           # Database and table creation script
├── gymretain_db.sql           # Full SQL dump with sample members & history
├── requirements.txt           # Python package dependencies
├── run.py                     # Main Flask server entry point
├── setup_database.py          # Automated database importer & validator
├── setup.bat                  # One-click Windows installer
├── start.bat                  # Windows server launcher
└── README.md                  # Comprehensive manual & guide
```

---

## 🔧 Troubleshooting Guide

### 1. `COULD NOT CONNECT TO MYSQL SERVER (PORT 3306)`
- **Cause**: XAMPP MySQL is turned off or blocked.
- **Solution**: Open XAMPP Control Panel and click **Start** next to MySQL. If port 3306 is occupied by standard Windows MySQL service (`MySQL80`), either stop the service in `services.msc` or update port to match in `.env`.

### 2. `Access denied for user 'root'@'localhost'`
- **Cause**: Your MySQL root user has a password set.
- **Solution**: Open `.env` and update `DATABASE_URL` with your password:
  ```env
  DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/gymretain_db
  ```

### 3. `'python' is not recognized as an internal or external command`
- **Cause**: Python was installed without checking "Add Python to PATH".
- **Solution**: Re-run the Python installer, select **Modify**, and make sure **Add Python to environment variables** is enabled.

### 4. `Port 5000 is already in use`
- **Cause**: Another program (or earlier instance of Python) is using port 5000.
- **Solution**: In PowerShell, run:
  ```powershell
  Get-Process -Name python | Stop-Process -Force
  ```
  Then restart with `python run.py`.

---

## 📄 License
This project is licensed under the MIT License — free for educational, personal, and commercial fitness deployments.
