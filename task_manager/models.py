"""
Task Manager - Database Models
SQLAlchemy models for User, Category, Task, and Subtask.
"""

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# Allowed values shared across models/routes/templates so they stay in sync.
PRIORITY_CHOICES = ('High', 'Medium', 'Low')
PRIORITY_COLORS = {'High': '#EF4444', 'Medium': '#F59E0B', 'Low': '#10B981'}


# ============================================================
# USER MODEL
# ============================================================
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    theme_preference = db.Column(db.String(10), default='light')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    categories = db.relationship('Category', backref='user', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and store password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a plaintext password against the stored hash."""
        if not password:
            return False
        return check_password_hash(self.password_hash, password)

    def get_initials(self):
        """Get initials from full name for the avatar circle."""
        parts = self.full_name.strip().split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.full_name[0].upper() if self.full_name else '?'

    def get_stats(self):
        """Get task statistics for the dashboard."""
        total = Task.query.filter_by(user_id=self.id).count()
        completed = Task.query.filter_by(user_id=self.id, is_completed=True).count()
        pending = total - completed
        progress = round((completed / total) * 100, 1) if total > 0 else 0
        return {
            'total': total,
            'completed': completed,
            'pending': pending,
            'progress': progress
        }

    def to_dict(self):
        return {
            'id': self.id,
            'full_name': self.full_name,
            'email': self.email,
            'theme_preference': self.theme_preference,
            'initials': self.get_initials(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'stats': self.get_stats()
        }

    def __repr__(self):
        return f'<User {self.email}>'


# ============================================================
# CATEGORY MODEL
# ============================================================
class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(7), nullable=False, default='#7C3AED')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Relationships
    tasks = db.relationship('Task', backref='category', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'user_id': self.user_id,
            'task_count': len(self.tasks)
        }

    def __repr__(self):
        return f'<Category {self.name}>'


# ============================================================
# TASK MODEL
# ============================================================
class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    priority = db.Column(db.String(10), nullable=False, default='Medium')  # High, Medium, Low
    due_date = db.Column(db.DateTime, nullable=True, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    subtasks = db.relationship('Subtask', backref='task', lazy=True, cascade='all, delete-orphan')

    def get_priority_color(self):
        """Return a hex color based on priority. Falls back to gray for
        any unexpected/invalid value so the UI never breaks."""
        return PRIORITY_COLORS.get(self.priority, '#6B7280')

    def is_overdue(self):
        """Check if task is past its due date (local time, since due_date
        is stored using the browser's local time from the picker)."""
        if self.due_date and not self.is_completed:
            return datetime.now() > self.due_date
        return False

    def days_until_due(self):
        """Number of whole days until due (local time). Returns None if
        there is no due date set."""
        if self.due_date:
            delta = self.due_date - datetime.now()
            return delta.days
        return None

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'priority': self.priority,
            'priority_color': self.get_priority_color(),
            'due_date': self.due_date.strftime('%Y-%m-%dT%H:%M') if self.due_date else None,
            'due_date_display': self.due_date.strftime('%b %d, %Y') if self.due_date else None,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'category_color': self.category.color if self.category else None,
            'is_completed': self.is_completed,
            'is_overdue': self.is_overdue(),
            'days_until_due': self.days_until_due(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else None,
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M') if self.completed_at else None,
            'subtasks': [s.to_dict() for s in self.subtasks],
            'subtask_progress': self.get_subtask_progress()
        }

    @property
    def subtask_progress(self):
        """Subtask completion summary, usable directly inside templates."""
        if not self.subtasks:
            return None
        total = len(self.subtasks)
        done = sum(1 for s in self.subtasks if s.is_completed)
        return {'total': total, 'completed': done, 'percentage': round((done / total) * 100)}

    def get_subtask_progress(self):
        """Method form of subtask_progress, used when building JSON for the API."""
        return self.subtask_progress

    def __repr__(self):
        return f'<Task {self.title[:30]}>'


# ============================================================
# SUBTASK MODEL
# ============================================================
class Subtask(db.Model):
    __tablename__ = 'subtasks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'title': self.title,
            'is_completed': self.is_completed
        }

    def __repr__(self):
        return f'<Subtask {self.title[:30]}>'
