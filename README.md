# CivicConnect
### AI-Powered Public Grievance and Civic Reporting System

CivicConnect is a web-based platform designed to simplify the process of reporting, tracking, and resolving public infrastructure and civic issues.

It connects citizens with the appropriate government departments through a centralized digital platform.

## Problem Statement

Citizens often face difficulties reporting public issues such as potholes, damaged streetlights, drainage problems, garbage accumulation, and water supply issues.

Traditional complaint systems may lack transparency, proper tracking, and effective communication.

CivicConnect aims to address these challenges through digital complaint registration, department-based assignment, location tracking, and AI-assisted duplicate complaint detection.

## Key Features

### 1. Citizen Module
- Citizen registration and login.
- Submit complaints with descriptions and photographs.
- Capture photographs using a mobile camera.
- GPS-based location support.
- Generate complaint tracking IDs.
- View complaint history and status.
- Track complaint progress.
- Submit feedback on resolved complaints.

### 2. Authority Module
- Department-specific authority login.
- View assigned complaints.
- Search and filter complaints.
- View complaint photographs and locations.
- Update complaint status.
- Add remarks and resolution details.

### 3. Admin Module
- Admin dashboard.
- Monitor registered users and complaints.
- Manage authorities and departments.
- View all complaints.
- Review AI duplicate detection results.
- Monitor complaint verification history.

### 4. AI-Assisted Duplicate Detection

CivicConnect uses a similarity-based approach to identify potentially duplicate complaints.

The detection system considers:

| Parameter | Weight |
|---|---:|
| Geographical location similarity | 35% |
| Complaint category match | 25% |
| Description similarity | 40% |

Results are classified as:
- 80% and above: Flagged
- 50% to below 80%: Pending Review
- Below 50%: Clear

### 5. Image Verification

The image verification module uses Pillow to inspect uploaded images, validate image files, and examine available EXIF metadata.

## Departments

1. Road Maintenance
2. Electrical
3. Sanitation and Drainage
4. Waste Management
5. Water Supply

## Complaint Workflow

1. Citizen submits a complaint.
2. System validates the submitted information.
3. A tracking ID is generated.
4. Complaint is routed to the appropriate department.
5. Authority reviews and accepts the complaint.
6. Authority updates the complaint status.
7. Complaint is marked as resolved after completion.
8. Citizen can provide feedback.

## Technology Stack

**Frontend**
- HTML5
- CSS3
- JavaScript
- Bootstrap 5
- Leaflet
- OpenStreetMap

**Backend**
- Python
- Flask
- Flask-Login
- Flask-SQLAlchemy

**Database**
- MySQL
- MySQL Workbench

**AI and Image Processing**
- Scikit-learn
- TF-IDF
- Cosine Similarity
- Geopy
- Pillow

**Development Tools**
- Visual Studio Code
- Postman
- Git
- GitHub

## Installation and Setup

### Prerequisites
- Python
- MySQL Server
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/AFZALKHAN611/CivicConnect.git
```

### 2. Navigate to the Project

```bash
cd CivicConnect
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure the Database

- Start MySQL Server.
- Create the database named `civic_grievance_db`.
- Configure the required database credentials and application settings in your local `.env` file.
- Refer to `config.py` for the required environment variable names.

Never upload your `.env` file or database credentials to GitHub.

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Project Structure

```text
CivicConnect/
│
├── ai_modules/
│   ├── duplicate_detection.py
│   └── image_verification.py
│
├── models/
│   ├── user.py
│   ├── complaint.py
│   ├── authority.py
│   ├── department.py
│   ├── complaint_history.py
│   ├── feedback.py
│   └── ...
│
├── routes/
│   ├── auth.py
│   ├── complaints.py
│   └── ...
│
├── static/
│   ├── css/
│   ├── images/
│   └── js/
│
├── templates/
│
├── app.py
├── config.py
├── extensions.py
├── requirements.txt
└── .gitignore
```

## Future Enhancements

- Progressive Web App (PWA) support.
- Public cloud deployment.
- Mobile installation support.
- Improved complaint analytics.
- Advanced AI-based verification.
- Notification system for complaint updates.

## Project Repository

GitHub: https://github.com/AFZALKHAN611/CivicConnect

## License

This project is currently developed as an academic/community project.