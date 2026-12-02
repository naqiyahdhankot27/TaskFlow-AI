# TaskFlow AI

**A smart, local-first task and project management web application** built with Python, Flask, SQLite, HTML, CSS, JavaScript, and scikit-learn.

TaskFlow AI helps users organise projects, manage tasks and deadlines, monitor progress, and review productivity from one dashboard. It also demonstrates a machine-learning workflow for estimating task deadline risk.

**Author:** Naqiyah  
**Project:** B.Tech Computer Science and Engineering (Artificial Intelligence)

---

## Contents

- [Project Overview](#project-overview)
- [Screenshots](#screenshots)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Run the Application](#run-the-application)
- [How to Use](#how-to-use)
- [Machine Learning Component](#machine-learning-component)
- [Database and Data Privacy](#database-and-data-privacy)
- [Testing](#testing)
- [Known Limitations](#known-limitations)
- [Future Enhancements](#future-enhancements)
- [Author](#author)

---

## Project Overview

Keeping track of multiple projects, tasks, priorities, and deadlines can be difficult when information is spread across different places. TaskFlow AI provides a centralised workspace where users can create projects, organise tasks, set deadlines, monitor completion, and review their productivity.

The application runs locally on the user's computer and stores information in an SQLite database. It includes account registration and login, user-specific data separation, task dependencies, a calendar, in-app deadline notifications, analytics, CSV export, and a Logistic Regression demonstration for deadline-risk estimation.

## Screenshots

### Dashboard
![TaskFlow AI dashboard](screenshots/dashboard.png)

### Create Account
![TaskFlow AI registration page](screenshots/registration.png)

### Tasks — Empty State
![TaskFlow AI tasks page empty state](screenshots/tasks-empty-state.png)

> The task screenshot shows the empty state. Add a screenshot with sample tasks here after creating demonstration data, if you want to show the populated task list in your GitHub presentation.

---

## Features

### 1. User Registration and Authentication
- Register with first name, last name, email address, password, and password confirmation.
- Log in using email and password.
- Password show/hide control and input validation.
- Passwords are stored as hashes using Werkzeug security utilities.
- Logout clears the active session.
- Protected application pages require the user to be logged in.

### 2. Profile and Password Management
- View and update profile details.
- Change password after entering the current password.
- Forgot-password flow creates a one-time local reset link.
- Reset links expire after 15 minutes and are invalidated after use.

**Password recovery note:** This is a local demonstration flow. The reset link is displayed by the application; email delivery through SMTP is not configured.

### 3. Multi-user Data Separation
- Each account has its own projects and tasks.
- Database queries use the signed-in user's ID when accessing personal records.
- Task operations and data exports are restricted to the current user's records.

### 4. Project Management
- Create projects and assign a colour to each project.
- Organise related tasks under projects.
- View project task counts and progress from the dashboard.

### 5. Task Management
- Create, update, and delete tasks.
- Add a title, description, category, priority, status, due date, estimated hours, and progress.
- Track task status as **To Do**, **In Progress**, or **Done**.
- Search tasks and filter by status or priority.
- View task progress and deadlines.

### 6. Task Dependencies
- Set a prerequisite task that must be completed first.
- Prevent a task from depending on itself.
- Validate dependency chains to prevent circular dependencies.
- Block completion of a dependent task while its prerequisite is unfinished.
- Keep dependency relationships consistent when a task is deleted.

### 7. Calendar
- View task deadlines in a monthly calendar.
- Navigate to previous and next months.
- Identify tasks by their due dates and priority.

### 8. In-app Notifications
- Generate reminders for overdue tasks and tasks due today or within the next three days.
- Avoid duplicate reminders for the same task and reminder period.
- Mark individual notifications or all notifications as read.
- Optional browser notifications work only while the relevant application page is open; they are not a background notification service.

### 9. Dashboard and Analytics
- View total, completed, active, and overdue task counts.
- Monitor overall task progress.
- View project progress.
- Review task distribution by status and priority on the Analytics page.

### 10. Machine-learning Deadline-risk Estimation
- Uses a local Logistic Regression model.
- Uses task information including days remaining, priority, estimated hours, and progress.
- Displays a deadline-risk estimate for tasks.

### 11. Machine-learning Evaluation
The ML Evaluation page reports:
- Accuracy
- Precision
- Recall
- F1-score
- ROC-AUC
- Confusion matrix
- Training and test split information

**Important:** The current model uses synthetic, rule-generated examples. Its evaluation metrics show how well the model reproduces those generated labels; they do not establish real-world prediction accuracy. A real-world model would need suitable historical task data and a separate, representative evaluation dataset.

### 12. CSV Export
- Download the signed-in user's task records as a CSV file.
- The export includes task and project information, category, priority, status, due date, estimated hours, progress, and creation time.

---

## Technology Stack

| Layer | Technology | Use |
|---|---|---|
| Backend | Python | Application logic |
| Web framework | Flask | Routing, sessions, and server-side rendering |
| Database | SQLite | Local persistent data storage |
| Frontend | HTML5, CSS3, JavaScript | User interface and browser interactions |
| Templates | Jinja2 | Dynamic HTML pages |
| Password security | Werkzeug | Password hashing and verification |
| Machine learning | scikit-learn | Logistic Regression pipeline and evaluation metrics |
| Data export | Python CSV utilities | CSV download |

No paid API or cloud database is required to run the project locally.

---

## Project Structure

```text
TaskFlow_AI/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
│   └── .gitkeep                 # Database is generated locally
│
├── templates/
│   ├── 404.html
│   ├── analytics.html
│   ├── auth.html
│   ├── base.html
│   ├── calendar.html
│   ├── dashboard.html
│   ├── ml_insights.html
│   ├── notifications.html
│   ├── profile.html
│   └── tasks.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── dashboard.js
│       ├── script.js
│       └── tasks.js
│
├── screenshots/
│   ├── dashboard.png
│   ├── registration.png
│   └── tasks-empty-state.png
│
└── documentation/
    ├── TaskFlow_Major_Project_Report.docx
    ├── README_Documentation.md
    └── diagrams/
        ├── architecture.png / .svg / .dot
        ├── context_dfd.png / .svg / .dot
        ├── er_diagram.png / .svg / .dot
        ├── level1_dfd.png / .svg / .dot
        └── use_case.png / .svg / .dot
```

The SQLite database and Flask secret key are created locally when the application runs. They are intentionally not included in the GitHub repository.

---

## Getting Started

### Requirements
- Python 3.10 or newer recommended.
- pip.
- VS Code or another Python editor.
- A modern web browser.
- Windows, macOS, or Linux.

### 1. Clone the repository

Replace `YOUR-GITHUB-USERNAME` with your GitHub username:

```bash
git clone https://github.com/YOUR-GITHUB-USERNAME/TaskFlow-AI.git
```

### 2. Open the project folder

Open the cloned `TaskFlow-AI` folder in VS Code.

### 3. Create a virtual environment

**Windows PowerShell:**
```powershell
python -m venv .venv
```

**macOS / Linux:**
```bash
python3 -m venv .venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**
```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, run the following in the current terminal and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

---

## Run the Application

From the project root, with the virtual environment activated:

```bash
python app.py
```

Open the local application in your browser:

```text
http://127.0.0.1:5000
```

Keep the terminal open while using the application. Press `Ctrl + C` in the terminal to stop the server.

On first launch, the application creates the local `data/` directory, SQLite database, and Flask secret key if they do not already exist.

---

## How to Use

1. Open the application at `http://127.0.0.1:5000`.
2. Register a new account.
3. Log in using the registered email and password.
4. Create a project from the dashboard.
5. Add tasks with due dates, priority, estimated hours, and progress.
6. Use the Tasks page to search, filter, update, or delete tasks.
7. Set prerequisites when one task depends on another.
8. Use Calendar to review deadlines by month.
9. Open Notifications to review deadline reminders.
10. Review progress on Dashboard and Analytics.
11. Open ML Evaluation to view the model metrics and confusion matrix.
12. Export your task list as a CSV file.
13. Use Profile to update account details or change your password.

---

## Machine Learning Component

The application uses a Logistic Regression model implemented with scikit-learn. The model pipeline includes feature scaling and classification.

Task features used by the model include:
- Days remaining until the due date.
- Task priority.
- Estimated hours.
- Current progress percentage.

The evaluation page displays common classification metrics and a confusion matrix using a held-out test split.

**Research limitation:** The labelled training examples are synthetic and generated from rules for demonstration. Therefore, the model's reported performance should not be interpreted as validated performance on real users or real project schedules.

---

## Database and Data Privacy

TaskFlow AI uses SQLite. The database is created automatically at:

```text
data/taskflow.db
```

The application stores account information, profile details, password-reset records, projects, tasks, and notifications. Task and project records are associated with the owning user.

The repository intentionally excludes:
- Local SQLite database files.
- The generated Flask secret key.
- Virtual environment folders.
- Python cache files.
- Local editor settings.

Do not commit real account information, passwords, password-reset links, database backups, or secret keys to a public repository.

---

## Testing

A manual verification checklist for the main application features:

- Register an account, log in, and log out.
- Register a second account and confirm that it cannot see the first account's tasks or projects.
- Create a project and add tasks with different priorities and statuses.
- Search and filter tasks.
- Create a prerequisite and dependent task; verify that the dependent task cannot be completed first.
- Verify that tasks appear on the correct calendar dates.
- Check reminders for overdue tasks and tasks due soon.
- Mark notifications as read.
- Review dashboard and analytics values.
- Open the ML Evaluation page and review its metrics and synthetic-data limitation.
- Change the account password and test the local password-reset flow.
- Export tasks to CSV and open the downloaded file.

---

## Known Limitations

- The project is configured for local use; public production deployment is not included.
- Password recovery displays a local reset link rather than sending an email.
- Browser notifications do not continue as a background service after the application page is closed.
- The ML model uses synthetic demonstration data, not historical real-world task outcomes.
- The project does not currently provide recurring-task management as a user-facing feature.

## Future Enhancements

- Email delivery for password recovery.
- More detailed reports and export options.
- Additional automated tests for authentication and multi-user access.
- Evaluation of deadline prediction using an appropriate real-world dataset.
- Production deployment with HTTPS and additional security hardening.

---

## Author

**Naqiyah**  
B.Tech — Computer Science and Engineering (Artificial Intelligence)

---

## Academic Project

TaskFlow AI was developed as an academic project to demonstrate full-stack web application development, database integration, authentication, task scheduling, productivity analytics, and a basic machine-learning workflow.
