/**
 * Task Manager - Shared Front-End JavaScript
 * Plain vanilla JS only (no bundler, no framework, no build step).
 * Safe to open and run directly in VS Code / any browser.
 */

// ============================================================
// TOAST NOTIFICATIONS
// ============================================================
function showToast(message, type) {
    type = type || 'success';
    var container = document.getElementById('toastContainer');
    if (!container) return;

    var toast = document.createElement('div');
    toast.className = 'toast ' + type;

    var icons = {
        success: 'ph-check-circle',
        error: 'ph-x-circle',
        warning: 'ph-warning',
        info: 'ph-info'
    };

    var iconClass = icons[type] || icons.info;
    var icon = document.createElement('i');
    icon.className = 'ph ' + iconClass;

    var span = document.createElement('span');
    span.textContent = message; // textContent avoids any HTML/script injection

    toast.appendChild(icon);
    toast.appendChild(span);
    container.appendChild(toast);

    setTimeout(function () {
        toast.classList.add('hiding');
        setTimeout(function () {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }, 3500);
}

// ============================================================
// TASK MODAL (Add / Edit)
// ============================================================
function openTaskModal() {
    var modal = document.getElementById('taskModal');
    if (!modal) return;

    setValue('taskId', '');
    setValue('taskTitle', '');
    setValue('taskDescription', '');
    setValue('taskPriority', 'Medium');
    setValue('taskDueDate', '');
    setValue('taskCategory', '');
    setValue('taskSubtasks', '');
    setText('modalTitle', 'Add New Task');

    loadCategoryOptions();

    modal.classList.remove('hidden');
    modal.style.display = 'flex';
}

function closeTaskModal() {
    var modal = document.getElementById('taskModal');
    if (!modal) return;
    modal.classList.add('hidden');
    modal.style.display = 'none';
}

function setValue(id, value) {
    var el = document.getElementById(id);
    if (el) el.value = value;
}

function setText(id, value) {
    var el = document.getElementById(id);
    if (el) el.textContent = value;
}

function loadCategoryOptions() {
    var select = document.getElementById('taskCategory');
    if (!select) return;

    // Only fetch if the dropdown hasn't been populated yet.
    if (select.options.length <= 1) {
        fetch('/api/categories')
            .then(function (r) { return r.json(); })
            .then(function (categories) {
                select.innerHTML = '<option value="">No Category</option>';
                categories.forEach(function (cat) {
                    var opt = document.createElement('option');
                    opt.value = cat.id;
                    opt.textContent = cat.name;
                    select.appendChild(opt);
                });
            })
            .catch(function () {
                // Silently ignore; the user can still save without categories.
            });
    }
}

function saveTask(event) {
    event.preventDefault();

    var taskId = document.getElementById('taskId').value;
    var title = document.getElementById('taskTitle').value.trim();
    var description = document.getElementById('taskDescription').value.trim();
    var priority = document.getElementById('taskPriority').value;
    var dueDate = document.getElementById('taskDueDate').value;
    var categoryId = document.getElementById('taskCategory').value;
    var subtasksRaw = document.getElementById('taskSubtasks').value;

    if (!title) {
        showToast('Title is required', 'warning');
        return;
    }

    var subtasks = subtasksRaw
        .split('\n')
        .map(function (s) { return s.replace(/^[-*]\s*/, '').trim(); })
        .filter(function (s) { return s.length > 0; });

    var data = {
        title: title,
        description: description,
        priority: priority,
        due_date: dueDate || null,
        category_id: categoryId ? parseInt(categoryId, 10) : null,
        subtasks: subtasks
    };

    var url = taskId ? ('/api/tasks/' + taskId) : '/api/tasks';
    var method = taskId ? 'PUT' : 'POST';

    fetch(url, {
        method: method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
        .then(function (r) {
            if (!r.ok) {
                return r.json().then(function (body) {
                    throw new Error(body.error || 'Failed to save task');
                });
            }
            return r.json();
        })
        .then(function () {
            showToast(taskId ? 'Task updated!' : 'Task created!', 'success');
            closeTaskModal();
            setTimeout(function () {
                if (window.location.pathname === '/tasks') {
                    window.location.reload();
                } else {
                    window.location.href = '/tasks';
                }
            }, 400);
        })
        .catch(function (err) {
            showToast(err.message || 'Error saving task', 'error');
        });
}

function editTask(taskId) {
    fetch('/api/tasks/' + taskId)
        .then(function (r) { return r.json(); })
        .then(function (task) {
            loadCategoryOptions();
            setValue('taskId', task.id);
            setValue('taskTitle', task.title);
            setValue('taskDescription', task.description || '');
            setValue('taskPriority', task.priority);
            setValue('taskCategory', task.category_id || '');
            setValue('taskDueDate', task.due_date || '');

            if (task.subtasks && task.subtasks.length) {
                var lines = task.subtasks.map(function (s) { return '- ' + s.title; });
                setValue('taskSubtasks', lines.join('\n'));
            } else {
                setValue('taskSubtasks', '');
            }

            setText('modalTitle', 'Edit Task');
            var modal = document.getElementById('taskModal');
            if (modal) {
                modal.classList.remove('hidden');
                modal.style.display = 'flex';
            }
        })
        .catch(function () {
            showToast('Could not load task', 'error');
        });
}

// ============================================================
// MODAL CLOSE ON ESCAPE / BACKDROP CLICK
// ============================================================
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        closeTaskModal();
    }
});

document.addEventListener('click', function (e) {
    var modal = document.getElementById('taskModal');
    if (modal && e.target === modal) {
        closeTaskModal();
    }
});

// ============================================================
// CONFIRMATION DIALOG HELPER
// ============================================================
function confirmDelete(message) {
    return window.confirm(message || 'Are you sure you want to delete this?');
}

// ============================================================
// SCROLL REVEAL (landing page, optional general use)
// ============================================================
function initScrollReveal() {
    if (!('IntersectionObserver' in window)) return;

    var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -30px 0px' });

    document.querySelectorAll('.scroll-reveal').forEach(function (el) {
        observer.observe(el);
    });
}

document.addEventListener('DOMContentLoaded', initScrollReveal);
