from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..database.db import get_db
from ..middleware.authentication import current_user
from ..middleware.permissions import require_role
from ..services.complaint_service import add_comment
from ..utils.security import csrf_token, require_csrf
from ..utils.validators import valid_comment

bp = Blueprint("staff", __name__)
def require_staff():
    user = current_user()
    if user is None:
        return None
    require_role(user, "staff")
    return user


def assigned_ticket(ticket_id, user_id):
    ticket = get_db().execute(
        """SELECT t.*, c.name AS category, s.name AS student_name
           FROM tickets t JOIN categories c ON c.id = t.category_id
           JOIN users s ON s.id = t.student_id
           WHERE t.id = ? AND t.assigned_staff_id = ?""",
        (ticket_id, user_id),
    ).fetchone()
    if ticket is None:
        abort(404)
    return ticket


@bp.get("/staff/dashboard")
def dashboard():
    user = require_staff()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    tickets = get_db().execute(
        """SELECT t.id, t.subject, t.status, t.updated_at, c.name AS category,
                  s.name AS student_name
           FROM tickets t JOIN categories c ON c.id = t.category_id
           JOIN users s ON s.id = t.student_id
           WHERE t.assigned_staff_id = ? ORDER BY t.updated_at DESC""",
        (user["id"],),
    ).fetchall()
    return render_template("staff/dashboard.html", user=user, tickets=tickets)


@bp.get("/staff/tickets")
def assigned_tickets():
    user = require_staff()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    tickets = get_db().execute(
        """SELECT t.id, t.subject, t.status, t.created_at, t.updated_at,
                  c.name AS category, s.name AS student_name
           FROM tickets t JOIN categories c ON c.id = t.category_id
           JOIN users s ON s.id = t.student_id
           WHERE t.assigned_staff_id = ? ORDER BY t.updated_at DESC""",
        (user["id"],),
    ).fetchall()
    return render_template("staff/assigned_complaints.html", user=user, tickets=tickets)


@bp.route("/staff/tickets/<int:ticket_id>", methods=["GET", "POST"])
def ticket_detail(ticket_id):
    user = require_staff()
    if user is None:
        return redirect("/login")
    if user["must_change_password"]:
        return redirect("/account/password")
    db = get_db()
    ticket = assigned_ticket(ticket_id, user["id"])

    if request.method == "POST":
        require_csrf()
        action = request.form.get("action", "")
        if action == "comment":
            body = request.form.get("body", "").strip()
            if not valid_comment(body):
                flash("Comment must be between 1 and 2,000 characters.", "error")
            else:
                add_comment(db, ticket_id, user["id"], body)
                flash("Comment added.", "success")
        elif action == "status":
            new_status = request.form.get("status", "")
            allowed_next = {
                "open": {"in_progress", "resolved"},
                "in_progress": {"resolved"},
                "resolved": {"closed", "in_progress"},
                "closed": set(),
            }
            if new_status not in allowed_next.get(ticket["status"], set()):
                abort(400)
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "UPDATE tickets SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
                (new_status, ticket_id),
            )
            db.execute(
                """INSERT INTO ticket_events
                   (ticket_id, actor_id, event_type, from_status, to_status, created_at)
                   VALUES (?, ?, 'status_changed', ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
                (ticket_id, user["id"], ticket["status"], new_status),
            )
            db.commit()
            flash("Ticket status updated.", "success")
        else:
            abort(400)
        return redirect(url_for("staff.ticket_detail", ticket_id=ticket_id))

    comments = db.execute(
        """SELECT c.body, c.created_at, u.name AS author_name, u.role AS author_role
           FROM comments c JOIN users u ON u.id = c.author_id
           WHERE c.ticket_id = ? ORDER BY c.created_at""",
        (ticket_id,),
    ).fetchall()
    events = db.execute(
        """SELECT e.event_type, e.from_status, e.to_status, e.created_at,
                  e.note, u.name AS actor_name
           FROM ticket_events e JOIN users u ON u.id = e.actor_id
           WHERE e.ticket_id = ? ORDER BY e.created_at""",
        (ticket_id,),
    ).fetchall()
    return render_template(
        "staff/update_complaint.html", user=user, ticket=ticket, comments=comments,
        events=events, csrf_token=csrf_token(),
    )
