# Personal Task Manager with Calendar Integration

A web-based productivity application for managing daily tasks, deadlines,
and visualizing them on an interactive calendar. Built for the Software
Engineering course assignment (Project 2).

## Features

### Core (assignment requirements)
- User registration / login / logout with hashed passwords
- Create, edit, delete, and complete tasks (title, description, priority, due date)
- Task categories (Work, Personal, Study, Health, Shopping + custom)
- Calendar view (month / week / day) with drag-and-drop rescheduling
- Color-coding by priority
- In-app popup reminders 15 minutes before a task is due
- Simulated email notifications (console log) on task create/update
- Search by keyword, filter by category / priority / status / due-date range
- Persistent storage in SQLite, auto-saved on every change

### Extra features (added for additional credit)
- Dashboard with live statistics, progress bar, and Chart.js charts
  (category breakdown donut chart, weekly completion bar chart)
- Subtasks with independent completion tracking and progress percentage
- CSV export of all tasks
- User profile page (edit info, change password)
- Dark mode toggle (persisted per-user)
- Daily motivation/tips carousel (bilingual EN/中文)
- Quick-add task widget on the dashboard

## Tech Stack

- **Backend:** Python 3 / Flask, Flask-SQLAlchemy
- **Database:** SQLite (file-based, zero configuration)
- **Frontend:** Server-rendered Jinja2 templates + plain vanilla JavaScript
  (no build step, no bundler — works directly in any browser/VS Code)
- **Libraries:** Chart.js (charts), FullCalendar (calendar view), Phosphor Icons

## Project Structure

```
taskmanager/
├── app.py                 # Flask app, routes, API endpoints
├── models.py               # SQLAlchemy models (User, Category, Task, Subtask)
├── config.py                # App + test configuration
├── requirements.txt
├── .gitignore
├── static/
│   ├── css/style.css
│   └── js/app.js
├── templates/
│   ├── base.html, landing.html, login.html, register.html
│   ├── dashboard.html, tasks.html, calendar.html, profile.html, error.html
├── tests/
│   └── test_app.py        # PyTest suite (positive/negative/boundary tests)
└── docs/
    └── diagrams/           # UML and ER diagrams for the report
```

## Setup & Run

```bash
# 1. Clone the repository
git clone <YOUR_REPO_URL>
cd taskmanager

# 2. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
```

Then open **http://localhost:5000** in your browser. The SQLite database
(`taskmanager.db`) is created automatically on first run.

## Running Tests

```bash
pytest -v
```

The suite uses an isolated in-memory database, so it never touches your
real `taskmanager.db`, and covers positive, negative, and boundary cases
for authentication, task CRUD, subtasks, and filtering.

## API Endpoints (summary)

| Method | Endpoint                          | Description                  |
|--------|------------------------------------|-------------------------------|
| GET/POST | `/api/tasks`                    | List / create tasks           |
| GET/PUT/DELETE | `/api/tasks/<id>`         | Read / update / delete a task |
| POST   | `/api/tasks/<id>/toggle`          | Toggle completion             |
| GET    | `/api/tasks/due-soon`              | Tasks due within 15 minutes   |
| POST   | `/api/tasks/<id>/subtasks`        | Add a subtask                 |
| POST   | `/api/subtasks/<id>/toggle`       | Toggle subtask completion     |
| DELETE | `/api/subtasks/<id>`               | Delete a subtask              |
| GET/POST | `/api/categories`                | List / create categories      |
| POST   | `/api/theme`                       | Update light/dark preference  |
| GET    | `/export/csv`                      | Export tasks as CSV           |

## Known Limitations

- No CSRF protection on forms (acceptable for a local course project; would
  add `flask-wtf` for production use).
- Email notifications are simulated via console logs rather than sent
  through a real SMTP server, as explicitly permitted by the course manual.
- Due dates are stored/interpreted in the server's local time, while
  `created_at`/`completed_at` are stored in UTC; this is documented and
  does not affect correctness in a single-timezone deployment.

## Author

Course: Software Engineering — Personal Task Manager with Calendar
Integration (Project 2)
