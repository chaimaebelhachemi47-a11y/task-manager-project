# Personal Task Manager with Calendar Integration

This is my Software Engineering course project (Project 2), a task manager
web app where you can create tasks, set due dates and priorities, organize
them into categories, and see everything on a calendar.

## What it does

The assignment asked for:
- Register, log in, and log out (passwords are hashed, never stored as plain text)
- Create, edit, delete, and mark tasks as complete
- Categories (Work, Personal, Study, Health, Shopping, plus your own)
- A calendar with month, week, and day views, and you can drag a task to
  reschedule it
- Tasks are color coded by priority
- A popup reminder shows up 15 minutes before a task is due
- A simulated email notification (it just prints to the console instead of
  actually sending an email, which the course manual allows)
- Search and filters: by keyword, category, priority, status, and due date range
- Everything saves automatically to a SQLite database

On top of that I added a few extra things for additional credit:
- A dashboard with stats and Chart.js charts (a category breakdown and a
  weekly completion chart)
- Subtasks/checklists inside each task, with a progress percentage
- CSV export of all your tasks
- A profile page where you can update your info or change your password
- Dark mode (it remembers your choice)
- A little motivational quote widget, in English and Chinese
- A quick add task box right on the dashboard

## Built with

- Python 3 and Flask, with Flask-SQLAlchemy for the database
- SQLite (no setup needed, it's just a file)
- Plain HTML, CSS, and JavaScript on the frontend, no React or build tools,
  rendered through Jinja2 templates
- Chart.js for the charts, FullCalendar for the calendar, Phosphor Icons for icons

## Folder layout
## How to run it

```bash
git clone <YOUR_REPO_URL>
cd taskmanager

python3 -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate

pip install -r requirements.txt

python app.py
```

Then just open http://localhost:5000 in your browser. The first time you
run it, it creates the database file for you automatically.

## Running the tests

```bash
pytest -v
```

The tests use a separate in-memory database, so they won't touch your
actual data. They cover login, task creation, subtasks, filtering, and a
few edge cases like what happens with an invalid priority value or trying
to open someone else's task.

## API endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET/POST | /api/tasks | list or create tasks |
| GET/PUT/DELETE | /api/tasks/<id> | read, update, or delete one task |
| POST | /api/tasks/<id>/toggle | mark complete or not |
| GET | /api/tasks/due-soon | tasks due in the next 15 minutes |
| POST | /api/tasks/<id>/subtasks | add a subtask |
| POST | /api/subtasks/<id>/toggle | check off a subtask |
| DELETE | /api/subtasks/<id> | remove a subtask |
| GET/POST | /api/categories | list or create categories |
| POST | /api/theme | switch light/dark mode |
| GET | /export/csv | download your tasks as a CSV |

## Things I know aren't perfect

- There's no CSRF protection on the forms. Fine for a local class project,
  but I'd add flask-wtf if this ever went anywhere real.
- The "email" is just a console log, not an actual email, which the course
  manual says is fine for this assignment.
- Due dates use your local time, but created_at and completed_at are
  stored in UTC. Doesn't cause any real problems running it in one time
  zone, just something I noticed and decided not to over-engineer a fix for.

## About

Software Engineering course project, Personal Task Manager with Calendar
Integration (Project 2).