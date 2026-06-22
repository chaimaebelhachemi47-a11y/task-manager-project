"""
Task Manager - Main Flask Application
Routes: auth, dashboard, tasks, calendar, profile, and JSON API endpoints.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from functools import wraps
from datetime import datetime, timedelta
from models import db, User, Category, Task, Subtask, PRIORITY_CHOICES
from config import Config
import csv
import io

# ============================================================
# APP FACTORY
# ============================================================
def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    db.init_app(app)

    with app.app_context():
        db.create_all()

    return app


app = create_app()


# ============================================================
# LOGIN REQUIRED DECORATOR
# ============================================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        # Also verify the user still exists in the database
        # (covers the case where the account was deleted elsewhere).
        user = User.query.get(session['user_id'])
        if not user:
            session.clear()
            flash('Your session expired. Please log in again.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    """Return the logged-in User object, or None if nobody is logged in."""
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if not user:
            session.clear()
        return user
    return None


def parse_due_date(raw_value):
    """Safely parse a due-date string coming from the client.
    Returns (datetime_or_None, error_message_or_None)."""
    if not raw_value:
        return None, None
    try:
        return datetime.fromisoformat(raw_value), None
    except (ValueError, TypeError):
        return None, 'Invalid date format. Expected YYYY-MM-DDTHH:MM.'


def simulate_email_notification(user, task, event):
    """The manual allows email reminders to be simulated with console logs
    instead of a real mail server. This keeps that requirement satisfied
    without needing SMTP credentials."""
    print(
        f'[EMAIL-SIM] To: {user.email} | Event: {event} | '
        f'Task: "{task.title}" | Due: {task.due_date if task.due_date else "N/A"}'
    )


# ============================================================
# MOTIVATION QUOTES (English + Chinese) - shown on the dashboard
# ============================================================
MOTIVATION_QUOTES = [
    {
        'title_en': 'Work smarter, not harder',
        'title_zh': '聪明工作，而非拼命工作',
        'tips': [
            'Tackle your hardest task first thing in the morning',
            'Break large tasks into smaller, actionable steps',
            'Take a 5-minute break after every 25 minutes of focus'
        ],
        'tips_zh': [
            '早上第一件事就是处理最困难的任务',
            '将大任务分解为更小、可操作的步骤',
            '每专注25分钟后休息5分钟'
        ]
    },
    {
        'title_en': 'Small steps lead to big achievements',
        'title_zh': '小步成就大目标',
        'tips': [
            'Write down 3 most important tasks each morning',
            'Celebrate small wins to stay motivated',
            'Review your progress at the end of each day'
        ],
        'tips_zh': [
            '每天早上写下3件最重要的任务',
            '庆祝小胜利以保持动力',
            '每天结束时回顾你的进展'
        ]
    },
    {
        'title_en': 'Consistency beats intensity',
        'title_zh': '坚持胜于强度',
        'tips': [
            'Set a regular schedule for task review',
            'Use the two-minute rule: if it takes < 2 min, do it now',
            'Keep your workspace organized for better focus'
        ],
        'tips_zh': [
            '为任务审查设定固定的时间表',
            '使用两分钟规则：如果不到2分钟，现在就做',
            '保持工作区整洁以获得更好的专注力'
        ]
    },
    {
        'title_en': 'Focus on progress, not perfection',
        'title_zh': '注重进步，而非完美',
        'tips': [
            'Done is better than perfect',
            'Learn from completed tasks to improve',
            "Don't let perfect be the enemy of good"
        ],
        'tips_zh': [
            '完成比完美更好',
            '从已完成的任务中学习改进',
            '不要让完美成为好的敌人'
        ]
    },
    {
        'title_en': 'Plan your day, own your time',
        'title_zh': '规划你的一天，掌控你的时间',
        'tips': [
            'Time-block your calendar for focused work',
            'Group similar tasks together for efficiency',
            'Set realistic deadlines you can actually meet'
        ],
        'tips_zh': [
            '在日历上为专注工作划分时间段',
            '将类似的任务组合在一起以提高效率',
            '设定你真正能够实现的现实期限'
        ]
    },
    {
        'title_en': 'Every expert was once a beginner',
        'title_zh': '每个专家都曾经是初学者',
        'tips': [
            'Start with the easiest task to build momentum',
            'Ask for help when you need it',
            'Track your growth by reviewing past achievements'
        ],
        'tips_zh': [
            '从最简单的任务开始以建立动力',
            '需要时寻求帮助',
            '通过回顾过去的成就来追踪你的成长'
        ]
    },
    {
        'title_en': 'Stay hungry, stay foolish',
        'title_zh': '求知若饥，虚心若愚',
        'tips': [
            'Learn one new thing related to your goals each day',
            'Embrace challenges as opportunities to grow',
            'Surround yourself with people who inspire you'
        ],
        'tips_zh': [
            '每天学习与目标相关的新知识',
            '将挑战视为成长的机会',
            '与激励你的人在一起'
        ]
    },
    {
        'title_en': 'The best time to start is now',
        'title_zh': '最好的开始时间就是现在',
        'tips': [
            'Stop procrastinating — start your first task now',
            'Use the 5-second rule: count down and begin',
            'Visualize how good it will feel to finish'
        ],
        'tips_zh': [
            '停止拖延 — 现在开始你的第一个任务',
            '使用五秒法则：倒数并开始',
            '想象完成后的美好感觉'
        ]
    }
]


# ============================================================
# DEFAULT CATEGORIES (created automatically for every new user)
# ============================================================
DEFAULT_CATEGORIES = [
    {'name': 'Work', 'color': '#3B82F6'},
    {'name': 'Personal', 'color': '#10B981'},
    {'name': 'Study', 'color': '#F59E0B'},
    {'name': 'Health', 'color': '#EF4444'},
    {'name': 'Shopping', 'color': '#8B5CF6'}
]


# ============================================================
# ROUTE: LANDING PAGE (not logged in)
# ============================================================
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('landing.html')


# ============================================================
# ROUTE: LOGIN
# ============================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    error_message = None

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            error_message = 'Please enter both email and password.'
        else:
            user = User.query.filter_by(email=email).first()

            if user and user.check_password(password):
                session['user_id'] = user.id
                session.permanent = True
                flash(f'Welcome back, {user.full_name}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                error_message = 'Invalid email or password.'

    return render_template('login.html', error_message=error_message)


# ============================================================
# ROUTE: REGISTER
# ============================================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        # Validation
        if not full_name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('register.html')

        # Create user
        user = User(full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()  # get user.id without a full commit yet

        # Create default categories for this user
        for cat in DEFAULT_CATEGORIES:
            db.session.add(Category(name=cat['name'], color=cat['color'], user_id=user.id))

        db.session.commit()
        session['user_id'] = user.id
        session.permanent = True
        flash('Account created successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')


# ============================================================
# ROUTE: LOGOUT
# ============================================================
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ============================================================
# ROUTE: DASHBOARD (Home - Logged In)
# ============================================================
@app.route('/dashboard')
@login_required
def dashboard():
    user = get_current_user()
    stats = user.get_stats()

    # Today's tasks (local time, since due_date is stored in local time)
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    today_tasks = Task.query.filter(
        Task.user_id == user.id,
        Task.due_date >= today_start,
        Task.due_date < today_end
    ).order_by(Task.priority.desc()).all()

    # Upcoming deadlines (next 3 days, not completed) - local time
    now = datetime.now()
    three_days = now + timedelta(days=3)
    upcoming = Task.query.filter(
        Task.user_id == user.id,
        Task.is_completed == False,
        Task.due_date >= now,
        Task.due_date <= three_days
    ).order_by(Task.due_date).limit(5).all()

    # Recent activity (last 10 completed tasks)
    recent_completed = Task.query.filter(
        Task.user_id == user.id,
        Task.is_completed == True,
        Task.completed_at.isnot(None)
    ).order_by(Task.completed_at.desc()).limit(10).all()

    # Category breakdown
    categories = Category.query.filter_by(user_id=user.id).all()
    category_data = []
    for cat in categories:
        count = Task.query.filter_by(user_id=user.id, category_id=cat.id).count()
        completed = Task.query.filter_by(user_id=user.id, category_id=cat.id, is_completed=True).count()
        category_data.append({
            'name': cat.name,
            'color': cat.color,
            'total': count,
            'completed': completed
        })

    # Weekly chart data (last 7 days, completion counts by day - UTC,
    # consistent with completed_at which is stored in UTC).
    weekly_data = []
    for i in range(6, -1, -1):
        day = datetime.utcnow() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = Task.query.filter(
            Task.user_id == user.id,
            Task.completed_at >= day_start,
            Task.completed_at < day_end
        ).count()
        weekly_data.append({
            'day': day.strftime('%a'),
            'count': count
        })

    return render_template('dashboard.html',
                           user=user,
                           stats=stats,
                           today_tasks=today_tasks,
                           upcoming=upcoming,
                           recent_completed=recent_completed,
                           category_data=category_data,
                           weekly_data=weekly_data,
                           quotes=MOTIVATION_QUOTES)


# ============================================================
# ROUTE: TASKS PAGE (list, search, filter, sort)
# ============================================================
@app.route('/tasks')
@login_required
def tasks():
    user = get_current_user()
    categories = Category.query.filter_by(user_id=user.id).all()

    # Get filter params
    search = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '').strip()
    priority_filter = request.args.get('priority', '').strip()
    status_filter = request.args.get('status', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    sort_by = request.args.get('sort', 'due_date').strip()

    # Build query
    query = Task.query.filter_by(user_id=user.id)

    if search:
        query = query.filter(
            db.or_(
                Task.title.contains(search),
                Task.description.contains(search)
            )
        )

    # category_filter arrives as a string from the URL query string; the
    # column is an Integer, so it must be cast safely before filtering.
    if category_filter:
        try:
            query = query.filter_by(category_id=int(category_filter))
        except ValueError:
            category_filter = ''  # ignore a bad value instead of crashing

    if priority_filter in PRIORITY_CHOICES:
        query = query.filter_by(priority=priority_filter)
    else:
        priority_filter = ''

    if status_filter == 'completed':
        query = query.filter_by(is_completed=True)
    elif status_filter == 'active':
        query = query.filter_by(is_completed=False)
    else:
        status_filter = ''

    # Due-date range filter (start of date_from .. end of date_to)
    if date_from:
        try:
            from_dt = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Task.due_date >= from_dt)
        except ValueError:
            date_from = ''
    if date_to:
        try:
            to_dt = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(Task.due_date < to_dt)
        except ValueError:
            date_to = ''

    # Sorting
    if sort_by == 'priority':
        query = query.order_by(
            db.case(
                (Task.priority == 'High', 1),
                (Task.priority == 'Medium', 2),
                (Task.priority == 'Low', 3),
                else_=4
            )
        )
    elif sort_by == 'title':
        query = query.order_by(Task.title)
    else:
        sort_by = 'due_date'
        query = query.order_by(Task.due_date)

    tasks_list = query.all()

    return render_template('tasks.html',
                           tasks=tasks_list,
                           categories=categories,
                           search=search,
                           category_filter=category_filter,
                           priority_filter=priority_filter,
                           status_filter=status_filter,
                           date_from=date_from,
                           date_to=date_to,
                           sort_by=sort_by)


# ============================================================
# ROUTE: CALENDAR PAGE
# ============================================================
@app.route('/calendar')
@login_required
def calendar():
    user = get_current_user()
    tasks_list = Task.query.filter_by(user_id=user.id).all()
    return render_template('calendar.html', tasks=tasks_list)


# ============================================================
# ROUTE: PROFILE PAGE
# ============================================================
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = get_current_user()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_info':
            full_name = request.form.get('full_name', '').strip()
            email = request.form.get('email', '').strip().lower()

            if not full_name or not email:
                flash('Name and email cannot be empty.', 'error')
            else:
                existing = User.query.filter(User.email == email, User.id != user.id).first()
                if existing:
                    flash('That email is already in use by another account.', 'error')
                else:
                    user.full_name = full_name
                    user.email = email
                    db.session.commit()
                    flash('Profile updated successfully!', 'success')

        elif action == 'change_password':
            current = request.form.get('current_password', '')
            new_pass = request.form.get('new_password', '')
            confirm = request.form.get('confirm_password', '')

            if not user.check_password(current):
                flash('Current password is incorrect.', 'error')
            elif new_pass != confirm:
                flash('New passwords do not match.', 'error')
            elif len(new_pass) < 6:
                flash('Password must be at least 6 characters.', 'error')
            else:
                user.set_password(new_pass)
                db.session.commit()
                flash('Password changed successfully!', 'success')

        return redirect(url_for('profile'))

    stats = user.get_stats()
    return render_template('profile.html', user=user, stats=stats)


# ============================================================
# ROUTE: UPDATE THEME PREFERENCE (AJAX)
# ============================================================
@app.route('/api/theme', methods=['POST'])
@login_required
def update_theme():
    data = request.get_json(silent=True) or {}
    theme = data.get('theme', 'light')
    if theme not in ('light', 'dark'):
        theme = 'light'
    user = get_current_user()
    user.theme_preference = theme
    db.session.commit()
    return jsonify({'status': 'success', 'theme': theme})


# ============================================================
# API: TASK CRUD
# ============================================================
@app.route('/api/tasks', methods=['GET', 'POST'])
@login_required
def api_tasks():
    user = get_current_user()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}

        title = (data.get('title') or '').strip()
        if not title:
            return jsonify({'error': 'Title is required'}), 400

        priority = data.get('priority', 'Medium')
        if priority not in PRIORITY_CHOICES:
            priority = 'Medium'

        category_id = data.get('category_id') or None
        if category_id is not None:
            valid_category = Category.query.filter_by(id=category_id, user_id=user.id).first()
            if not valid_category:
                return jsonify({'error': 'Invalid category'}), 400

        due_date, error = parse_due_date(data.get('due_date'))
        if error:
            return jsonify({'error': error}), 400

        task = Task(
            user_id=user.id,
            title=title,
            description=(data.get('description') or '').strip(),
            priority=priority,
            category_id=category_id,
            due_date=due_date
        )

        db.session.add(task)
        db.session.commit()

        # Handle subtasks
        for st_title in data.get('subtasks', []):
            if isinstance(st_title, str) and st_title.strip():
                db.session.add(Subtask(task_id=task.id, title=st_title.strip()))
        db.session.commit()

        if task.due_date:
            simulate_email_notification(user, task, 'task_created')

        return jsonify(task.to_dict()), 201

    # GET - return all tasks for the logged-in user
    tasks_list = Task.query.filter_by(user_id=user.id).all()
    return jsonify([t.to_dict() for t in tasks_list])


@app.route('/api/tasks/<int:task_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_task_detail(task_id):
    user = get_current_user()
    task = Task.query.filter_by(id=task_id, user_id=user.id).first()

    if not task:
        return jsonify({'error': 'Task not found'}), 404

    if request.method == 'GET':
        return jsonify(task.to_dict())

    elif request.method == 'PUT':
        data = request.get_json(silent=True) or {}

        if 'title' in data:
            title = (data['title'] or '').strip()
            if not title:
                return jsonify({'error': 'Title cannot be empty'}), 400
            task.title = title

        if 'description' in data:
            task.description = (data['description'] or '').strip()

        if 'priority' in data:
            if data['priority'] not in PRIORITY_CHOICES:
                return jsonify({'error': 'Invalid priority'}), 400
            task.priority = data['priority']

        if 'category_id' in data:
            category_id = data['category_id'] or None
            if category_id is not None:
                valid_category = Category.query.filter_by(id=category_id, user_id=user.id).first()
                if not valid_category:
                    return jsonify({'error': 'Invalid category'}), 400
            task.category_id = category_id

        if 'due_date' in data:
            due_date, error = parse_due_date(data['due_date'])
            if error:
                return jsonify({'error': error}), 400
            task.due_date = due_date

        if 'is_completed' in data:
            task.is_completed = bool(data['is_completed'])
            task.completed_at = datetime.utcnow() if task.is_completed else None

        db.session.commit()

        if task.due_date:
            simulate_email_notification(user, task, 'task_updated')

        return jsonify(task.to_dict())

    elif request.method == 'DELETE':
        db.session.delete(task)
        db.session.commit()
        return jsonify({'status': 'deleted'}), 200


# ============================================================
# API: TOGGLE TASK COMPLETION
# ============================================================
@app.route('/api/tasks/<int:task_id>/toggle', methods=['POST'])
@login_required
def api_toggle_task(task_id):
    user = get_current_user()
    task = Task.query.filter_by(id=task_id, user_id=user.id).first()

    if not task:
        return jsonify({'error': 'Task not found'}), 404

    task.is_completed = not task.is_completed
    task.completed_at = datetime.utcnow() if task.is_completed else None
    db.session.commit()

    return jsonify(task.to_dict())


# ============================================================
# API: SUBTASKS
# ============================================================
@app.route('/api/tasks/<int:task_id>/subtasks', methods=['POST'])
@login_required
def api_add_subtask(task_id):
    user = get_current_user()
    task = Task.query.filter_by(id=task_id, user_id=user.id).first()

    if not task:
        return jsonify({'error': 'Task not found'}), 404

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'Title is required'}), 400

    subtask = Subtask(task_id=task_id, title=title)
    db.session.add(subtask)
    db.session.commit()

    return jsonify(subtask.to_dict()), 201


@app.route('/api/subtasks/<int:subtask_id>/toggle', methods=['POST'])
@login_required
def api_toggle_subtask(subtask_id):
    user = get_current_user()
    subtask = Subtask.query.join(Task).filter(
        Subtask.id == subtask_id,
        Task.user_id == user.id
    ).first()

    if not subtask:
        return jsonify({'error': 'Subtask not found'}), 404

    subtask.is_completed = not subtask.is_completed
    db.session.commit()

    return jsonify(subtask.to_dict())


@app.route('/api/subtasks/<int:subtask_id>', methods=['DELETE'])
@login_required
def api_delete_subtask(subtask_id):
    user = get_current_user()
    subtask = Subtask.query.join(Task).filter(
        Subtask.id == subtask_id,
        Task.user_id == user.id
    ).first()

    if not subtask:
        return jsonify({'error': 'Subtask not found'}), 404

    db.session.delete(subtask)
    db.session.commit()

    return jsonify({'status': 'deleted'})


# ============================================================
# API: CATEGORIES
# ============================================================
@app.route('/api/categories', methods=['GET', 'POST'])
@login_required
def api_categories():
    user = get_current_user()

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        name = (data.get('name') or '').strip()
        if not name:
            return jsonify({'error': 'Category name is required'}), 400

        cat = Category(
            name=name,
            color=data.get('color', '#7C3AED'),
            user_id=user.id
        )
        db.session.add(cat)
        db.session.commit()
        return jsonify(cat.to_dict()), 201

    categories = Category.query.filter_by(user_id=user.id).all()
    return jsonify([c.to_dict() for c in categories])


# ============================================================
# ROUTE: EXPORT CSV
# ============================================================
@app.route('/export/csv')
@login_required
def export_csv():
    user = get_current_user()
    tasks_list = Task.query.filter_by(user_id=user.id).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Title', 'Description', 'Priority', 'Due Date', 'Category', 'Completed', 'Created At'])

    for task in tasks_list:
        writer.writerow([
            task.title,
            task.description or '',
            task.priority,
            task.due_date.strftime('%Y-%m-%d %H:%M') if task.due_date else '',
            task.category.name if task.category else '',
            'Yes' if task.is_completed else 'No',
            task.created_at.strftime('%Y-%m-%d') if task.created_at else ''
        ])

    output.seek(0)
    return output.getvalue(), 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=my_tasks.csv'
    }


# ============================================================
# API: TASKS DUE SOON (powers the in-app popup reminders)
# Uses LOCAL time (not UTC) because due_date is stored in local time
# from the HTML datetime-local input.
# ============================================================
@app.route('/api/tasks/due-soon')
@login_required
def api_tasks_due_soon():
    """Tasks due within the next 15 minutes, per the manual's requirement
    ('in-app popup reminders 15 minutes before due time')."""
    user = get_current_user()
    now = datetime.now()
    soon = now + timedelta(minutes=15)

    tasks_list = Task.query.filter(
        Task.user_id == user.id,
        Task.is_completed == False,
        Task.due_date >= now,
        Task.due_date <= soon
    ).order_by(Task.due_date).all()

    return jsonify([t.to_dict() for t in tasks_list])


# ============================================================
# CONTEXT PROCESSOR: make the current user available in all templates
# ============================================================
@app.context_processor
def inject_user():
    return {'current_user': get_current_user()}


# ============================================================
# ERROR HANDLERS
# ============================================================
@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', code=404, message='Page not found'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('error.html', code=500, message='Something went wrong'), 500


# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
