# RUEDAS Library Management System

**Author:** Jordan Emanuel Ruedas Vázquez  
**Project Type:** Full-Stack Web Application (Flask + MongoDB)  
**Core Technologies:** Python 3.9+, Flask, MongoDB (Atlas), SendGrid API, PDFKit, HTML5, CSS3, JavaScript  
**Deployment:** Localhost / Cloud (Render / PythonAnywhere)  
**Video Demo:** [Watch on YouTube](https://www.youtube.com/watch?v=dxGYZ7Qxe5w)



## 📋 Executive Summary

The **RUEDAS Library Management System** is a full-stack web application designed to digitize the operational workflow of small-to-medium bookstores and religious community libraries. 

Developed specifically for the *"Fuente de Sabiduría"* bookstore at the *Maranatha Christian Temple* in Guadalupe, Nuevo León, this system replaces fragmented manual processes (Excel spreadsheets and Word templates) with an integrated, real-time management platform. It centralizes inventory control, user registration, and sales processing into a single, minimalist interface, significantly reducing data entry errors, eliminating task duplication, and ensuring compliance with internal and external audit requirements.



## 🎯 Business Context & Problem Statement

According to the National Institute of Statistics and Geography (INEGI), while Mexico hosts over 6 million retail establishments, only 20.7% utilize the internet for business management, with an even smaller fraction performing real-time inventory or sales tracking (INEGI, 2021; 2023). 

The *"Fuente de Sabiduría"* bookstore faced the following critical inefficiencies:
- **Fragmented Data:** Inventory, customer records, and sales were managed across disparate Excel files and Word documents.
- **Manual Errors:** Data duplication and typographical errors during peak hours slowed down customer service.
- **Slow Reporting:** Generating financial or operational reports for internal audits or ecclesiastical authorities required significant manual compilation time.
- **Inefficient Training:** New staff required separate training for each software tool.

RUEDAS addresses these issues by providing an intuitive, web-based portal that unifies all core business functions.


## 🧩 Project Architecture

The application follows a standard Flask MVC (Model-View-Controller) structure:

```
RUEDAS-LIBRARY-SYSTEM-MAIN/
├── app.py # Main Flask application & route definitions
├── .env.example # Environment variables (API keys, DB URI)
├── static/ # Static assets (CSS, JS, images, PDFs)
│ ├── styles.css # Global UI styling
│ ├── login.css, perfil.css, ... # Module-specific styles
│ ├── app.js, script.js # Client-side interactivity & validations
│ ├── logo.png # Branding assets
│ └── video.mp4 # Background video for landing page
├── templates/ # HTML templates (Jinja2)
│ ├── base.html # Base layout with navbar & footer
│ ├── home.html # Authenticated landing page
│ ├── login.html # Login form with password recovery
│ ├── register.html # New user registration
│ ├── recuperar_contrasena.html # Password reset request
│ ├── restablecer_contrasena.html # Token-based password reset
│ ├── libros.html # Inventory CRUD interface
│ ├── usuarios.html # Customer management interface
│ ├── ventas.html # Sales registration & transaction history
│ ├── mi_perfil.html # User profile view
│ └── recibo.html # PDF invoice template (server-side rendered)
└── Ex_Ordinario_1.pdf # Original project documentation & UML diagrams
```

## 🚀 Module Breakdown & Technical Deep Dive

### 1. Back-End Architecture (Flask & RESTful Routes)
- **Authentication System:** Implements secure password hashing using `flask-bcrypt`. Session management tracks logged-in users via Flask's built-in `session` object.
- **Password Recovery Flow:** Utilizes `itsdangerous` to generate time-limited, cryptographically signed tokens for secure password reset links sent via email.
- **MongoDB Integration:** Uses `pymongo` to connect to a MongoDB Atlas cluster. The database (`db1`) contains five main collections: `admin`, `libros`, `usuarios`, `ventas`, and `detalle_venta`. 
- **PDF Generation:** The backend renders the `recibo.html` template as a string and converts it to a PDF using `pdfkit`, which interfaces with the `wkhtmltopdf` binary for high-fidelity conversion.
- **Email Automation:** Integrates the **SendGrid API** to send transactional emails. Upon completing a sale, the system automatically attaches the generated PDF receipt and dispatches it to the customer's registered email address.

### 2. Front-End Architecture & User Experience
- **Responsive Design:** The UI is built with CSS Grid and Flexbox, ensuring a clean, spreadsheet-inspired layout that adapts to desktop and mobile screens (criteria set by the business requirements).
- **CRUD Operations:** The `Libros` and `Usuarios` modules feature dynamic tables that allow for Create, Read, Update, and Delete operations with instant visual feedback.
- **Dynamic Sales Form:** The sales interface (`ventas.html`) allows users to dynamically add multiple books to a single transaction. The "Total" and "Change" fields update in real-time using JavaScript event listeners.
- **Client-Side Validation:** Real-time input validation is enforced via JavaScript to ensure phone numbers have 10 digits, emails are in a valid format, and stock quantities are not exceeded.

### 3. Database Schema (MongoDB)
The application leverages MongoDB's document-oriented structure to store transactions as flexible JSON-like documents:

- **`libros`:** Stores ISBN, Title, Author, Editorial, Year, Quantity (Stock), and Price.
- **`usuarios`:** Stores First Name, Last Name, Email, and Phone.
- **`ventas`:** Stores nested documents containing the `usuario_id`, an array of purchased books (with quantities and unit prices), total amount, amount paid, change returned, and a timestamp.


## ⚙️ Environment Setup & Dependencies

### 1. Prerequisites
- Python 3.9 or higher.
- A MongoDB Atlas cluster URI (free tier is sufficient).
- A SendGrid API Key for email functionality.
- `wkhtmltopdf` installed on your system (required for PDFKit).
- A `.env` file created in the root directory with the following variables:


MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/
SECRET_KEY=your_secure_secret_key_here
SENDGRID_API_KEY=your_sendgrid_api_key_here
EMAIL_SENDER=your_sender_email@example.com

2. Installation & Setup
bash

# 1. Create a virtual environment
python -m venv venv

# 2. Activate the environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. Install required dependencies
pip install flask pymongo python-dotenv flask-bcrypt sendgrid itsdangerous pdfkit

🧪 How to Run the Project

    Ensure your .env file is configured with your MongoDB URI and API keys.
    Ensure wkhtmltopdf is installed at the correct path (update path_wkhtmltopdf in app.py if necessary).
    Run the Flask application:

bash

python app.py

    Open your web browser and navigate to:

text

http://127.0.0.1:5000

    Register a new administrative user via the /registro route, log in, and begin managing the library.

📊 Key Technical Variables Explained
Variable (File)	Description	Data Type
client (app.py)	The PyMongo client object that manages the connection to the MongoDB Atlas cluster.	MongoClient
db (app.py)	A reference to the specific database (db1) used by the application.	Database
serializer (app.py)	An itsdangerous serializer used to generate and verify cryptographically signed password-reset tokens.	URLSafeTimedSerializer
venta_data (app.py)	A Python dictionary structure containing the entire sale payload before insertion into MongoDB.	dict
path_wkhtmltopdf (app.py)	The file system path to the wkhtmltopdf executable used by pdfkit to render PDFs.	str
libros	The MongoDB collection object representing the book inventory database.	Collection
🎯 Key Features

    Secure Authentication: BCrypt-hashed passwords and session-based login protection.
    Inventory Management: Full CRUD operations for books with automatic stock deduction upon sale.
    Customer Management: Registration and tracking of customer contact details for targeted follow-ups.
    Automated Receipts: One-click generation and email delivery of professional PDF receipts.
    Real-Time Stock Adjustment: Inventory levels update instantly when a sale is processed.
    Audit-Ready Logs: Every transaction is stored in the database, making it easy to generate historical sales reports for audits.
