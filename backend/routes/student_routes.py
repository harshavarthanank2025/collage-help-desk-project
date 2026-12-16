from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..database.db import get_db
from ..middleware.authentication import current_user
from ..middleware.permissions import require_role
from ..services.complaint_service import add_comment
from ..utils.security import csrf_token, require_csrf
from ..utils.validators import valid_comment

bp = Blueprint("student", __name__)


def require_student():
    user = current_user()
    if user is None:
        return None
    require_role(user, "student")
    return user


@bp.get("/student/dashboard")
def dashboard():
    user = require_student()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    tickets = get_db().execute(
        """SELECT t.id, t.subject, t.status, t.updated_at, c.name AS category
           FROM tickets t JOIN categories c ON c.id = t.category_id
           WHERE t.student_id = ? ORDER BY t.updated_at DESC LIMIT 8""",
        (user["id"],),
    ).fetchall()
    return render_template("student/dashboard.html", user=user, tickets=tickets)


@bp.get("/student/tickets")
def my_tickets():
    user = require_student()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    tickets = get_db().execute(
        """SELECT t.id, t.subject, t.status, t.created_at, t.updated_at,
                  c.name AS category
           FROM tickets t JOIN categories c ON c.id = t.category_id
           WHERE t.student_id = ? ORDER BY t.updated_at DESC""",
        (user["id"],),
    ).fetchall()
    return render_template("student/my_complaints.html", user=user, tickets=tickets)


@bp.route("/student/tickets/<int:ticket_id>", methods=["GET", "POST"])
def ticket_detail(ticket_id):
    user = require_student()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    db = get_db()
    ticket = db.execute(
        """SELECT t.*, c.name AS category, u.name AS staff_name
           FROM tickets t JOIN categories c ON c.id = t.category_id
           LEFT JOIN users u ON u.id = t.assigned_staff_id
           WHERE t.id = ? AND t.student_id = ?""",
        (ticket_id, user["id"]),
    ).fetchone()
    if ticket is None:
        abort(404)

    if request.method == "POST":
        require_csrf()
        body = request.form.get("body", "").strip()
        if not valid_comment(body):
            flash("Comment must be between 1 and 2,000 characters.", "error")
        else:
            add_comment(db, ticket_id, user["id"], body)
            flash("Your comment was added.", "success")
            return redirect(url_for("student.ticket_detail", ticket_id=ticket_id))

    comments = db.execute(
        """SELECT c.body, c.created_at, u.name AS author_name, u.role AS author_role
           FROM comments c JOIN users u ON u.id = c.author_id
           WHERE c.ticket_id = ? ORDER BY c.created_at""",
        (ticket_id,),
    ).fetchall()
    events = db.execute(
        """SELECT e.event_type, e.from_status, e.to_status,
                  e.created_at, e.note, u.name AS actor_name
           FROM ticket_events e JOIN users u ON u.id = e.actor_id
           WHERE e.ticket_id = ? ORDER BY e.created_at""",
        (ticket_id,),
    ).fetchall()
    return render_template(
        "student/complaint_details.html", user=user, ticket=ticket,
        comments=comments, events=events, csrf_token=csrf_token(),
    )


@bp.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    user = require_student()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    db = get_db()
    token = csrf_token()
    error = None
    success = None

    if request.method == "POST":
        require_csrf()
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()
        category_text = request.form.get("category_id", "")
        if not 5 <= len(subject) <= 100:
            error = "Subject must be 5 to 100 characters."
        elif not 10 <= len(description) <= 2000:
            error = "Description must be 10 to 2,000 characters."
        else:
            try:
                category_id = int(category_text)
            except ValueError:
                category_id = 0
            category = db.execute(
                "SELECT id FROM categories WHERE id = ?", (category_id,)
            ).fetchone()
            if category is None:
                error = "Choose a valid category."
            else:
                db.execute("BEGIN IMMEDIATE")
                cursor = db.execute(
                    """INSERT INTO tickets
                       (student_id, category_id, subject, description, status,
                        created_at, updated_at)
                       VALUES (?, ?, ?, ?, 'open',
                               strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                               strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
                    (user["id"], category_id, subject, description),
                )
                ticket_id = cursor.lastrowid
                db.execute(
                    """INSERT INTO ticket_events
                       (ticket_id, actor_id, event_type, to_status, created_at)
                       VALUES (?, ?, 'created', 'open',
                               strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
                    (ticket_id, user["id"]),
                )
                db.commit()
                return redirect(url_for("student.ticket_detail", ticket_id=ticket_id))

    categories = db.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    return render_template(
        "student/submit_complaint.html", categories=categories,
        csrf_token=token, error=error, success=success, user=user,
    )
