import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from ..database.db import get_db
from ..middleware.permissions import require_role
from ..services.user_service import create_user, normalize_email
from ..utils.security import csrf_token as shared_csrf_token, require_csrf
from ..utils.validators import valid_email, valid_name, valid_password

bp = Blueprint("admin", __name__)


def csrf_token():
    return shared_csrf_token()


def require_admin():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    user = get_db().execute(
        "SELECT role, active, session_version FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if (
        user is None
        or not user["active"]
        or user["session_version"] != session.get("session_version")
    ):
        session.clear()
        return None

    require_role(user, "admin")

    return user


@bp.route("/admin/users", methods=["GET", "POST"])
def users_page():
    if require_admin() is None:
        return redirect("/login")

    token = csrf_token()
    error = None

    if request.method == "POST":
        require_csrf()

        name = request.form.get("name", "").strip()
        email = normalize_email(request.form.get("email", ""))
        role = request.form.get("role", "")
        password = request.form.get("temporary_password", "")

        if not valid_name(name) or not valid_email(email):
            error = "Name and email are required."
        elif role not in ("student", "staff"):
            error = "Choose Student or Staff."
        elif not valid_password(password):
            error = "Temporary password must be 12 to 128 characters."
        else:
            try:
                create_user(get_db(), name, email, password, role, True)
                return redirect("/admin/users")
            except sqlite3.IntegrityError:
                error = "That email is already in use."

    users = get_db().execute(
        """
        SELECT id, name, email, role, active
        FROM users
        WHERE role IN ('student', 'staff')
        ORDER BY name
        """
    ).fetchall()

    return render_template(
        "admin/manage_users.html",
        users=users,
        csrf_token=token,
        error=error,
    )

@bp.post("/admin/users/<int:user_id>/active")
def change_user_active(user_id):
    if require_admin() is None:
        return redirect("/login")

    require_csrf()

    active_raw = request.form.get("active", "")
    if active_raw not in ("0", "1"):
        abort(400)

    new_active = int(active_raw)
    db = get_db()
    db.execute("BEGIN IMMEDIATE")

    target = db.execute(
        "SELECT role FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if target is None or target["role"] not in ("student", "staff"):
        db.rollback()
        abort(404)

    if new_active == 0 and target["role"] == "staff":
        open_work = db.execute(
            """
            SELECT COUNT(*) AS total FROM tickets
            WHERE assigned_staff_id = ?
              AND status IN ('open', 'in_progress')
            """,
            (user_id,),
        ).fetchone()["total"]

        if open_work:
            db.rollback()
            abort(409)

    db.execute(
        """
        UPDATE users
        SET active = ?, session_version = session_version + 1
        WHERE id = ?
        """,
        (new_active, user_id),
    )
    db.commit()

    return redirect("/admin/users")


@bp.get("/admin/dashboard")
def dashboard():
    if require_admin() is None:
        return redirect("/login")
    db = get_db()
    totals = db.execute(
        "SELECT status, COUNT(*) AS total FROM tickets GROUP BY status"
    ).fetchall()
    recent = db.execute(
        """SELECT t.id, t.subject, t.status, t.updated_at,
                  s.name AS student_name, c.name AS category
           FROM tickets t JOIN users s ON s.id = t.student_id
           JOIN categories c ON c.id = t.category_id
           ORDER BY t.updated_at DESC LIMIT 10"""
    ).fetchall()
    return render_template("admin/dashboard.html", totals=totals, recent=recent)


@bp.get("/admin/tickets")
def manage_tickets():
    if require_admin() is None:
        return redirect("/login")
    status = request.args.get("status", "")
    if status not in ("", "open", "in_progress", "resolved", "closed"):
        abort(400)
    query = """SELECT t.id, t.subject, t.status, t.updated_at,
                      s.name AS student_name, c.name AS category,
                      staff.name AS staff_name
               FROM tickets t JOIN users s ON s.id = t.student_id
               JOIN categories c ON c.id = t.category_id
               LEFT JOIN users staff ON staff.id = t.assigned_staff_id"""
    params = ()
    if status:
        query += " WHERE t.status = ?"
        params = (status,)
    query += " ORDER BY t.updated_at DESC"
    tickets = get_db().execute(query, params).fetchall()
    return render_template(
        "admin/manage_complaints.html", tickets=tickets, selected_status=status
    )


@bp.route("/admin/tickets/<int:ticket_id>/assign", methods=["GET", "POST"])
def assign_ticket(ticket_id):
    if require_admin() is None:
        return redirect("/login")
    db = get_db()
    ticket = db.execute(
        """SELECT t.*, s.name AS student_name, c.name AS category,
                  staff.name AS staff_name
           FROM tickets t JOIN users s ON s.id = t.student_id
           JOIN categories c ON c.id = t.category_id
           LEFT JOIN users staff ON staff.id = t.assigned_staff_id
           WHERE t.id = ?""",
        (ticket_id,),
    ).fetchone()
    if ticket is None:
        abort(404)
    if request.method == "POST":
        require_csrf()
        raw_id = request.form.get("staff_id", "")
        try:
            staff_id = int(raw_id) if raw_id else 0
        except ValueError:
            abort(400)
        staff = None
        if staff_id:
            staff = db.execute(
                "SELECT id FROM users WHERE id = ? AND role = 'staff' AND active = 1",
                (staff_id,),
            ).fetchone()
            if staff is None:
                flash("Select an active staff account.", "error")
                return redirect(url_for("admin.assign_ticket", ticket_id=ticket_id))
        new_staff_id = staff_id or None
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "UPDATE tickets SET assigned_staff_id = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
            (new_staff_id, ticket_id),
        )
        db.execute(
            """INSERT INTO ticket_events
               (ticket_id, actor_id, event_type, from_staff_id, to_staff_id, note, created_at)
               VALUES (?, ?, 'assigned', ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
            (ticket_id, session["user_id"], ticket["assigned_staff_id"], new_staff_id,
             "Assignment updated" if new_staff_id else "Assignment removed"),
        )
        db.commit()
        flash("Ticket assignment updated.", "success")
        return redirect(url_for("admin.manage_tickets"))

    staff_members = db.execute(
        "SELECT id, name, email FROM users WHERE role = 'staff' AND active = 1 ORDER BY name"
    ).fetchall()
    events = db.execute(
        """SELECT e.event_type, e.from_status, e.to_status, e.from_staff_id,
                  e.to_staff_id, e.created_at, e.note,
                  u.name AS actor_name
           FROM ticket_events e JOIN users u ON u.id = e.actor_id
           WHERE e.ticket_id = ? ORDER BY e.created_at""",
        (ticket_id,),
    ).fetchall()
    return render_template(
        "admin/assign_complaint.html", ticket=ticket, staff_members=staff_members,
        events=events, csrf_token=csrf_token(),
    )


@bp.post("/admin/tickets/<int:ticket_id>/status")
def admin_change_ticket_status(ticket_id):
    if require_admin() is None:
        return redirect("/login")
    require_csrf()
    new_status = request.form.get("status", "")
    if new_status not in ("open", "in_progress", "resolved", "closed"):
        abort(400)
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    ticket = db.execute("SELECT status FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if ticket is None:
        db.rollback()
        abort(404)
    if ticket["status"] != new_status:
        db.execute(
            "UPDATE tickets SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
            (new_status, ticket_id),
        )
        db.execute(
            """INSERT INTO ticket_events
               (ticket_id, actor_id, event_type, from_status, to_status, created_at)
               VALUES (?, ?, 'status_changed', ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))""",
            (ticket_id, session["user_id"], ticket["status"], new_status),
        )
    db.commit()
    flash("Ticket status updated.", "success")
    return redirect(url_for("admin.assign_ticket", ticket_id=ticket_id))


@bp.route("/admin/categories", methods=["GET", "POST"])
def manage_categories():
    if require_admin() is None:
        return redirect("/login")
    db = get_db()
    error = None
    if request.method == "POST":
        require_csrf()
        name = request.form.get("name", "").strip()
        if not 2 <= len(name) <= 60:
            error = "Category name must be 2 to 60 characters."
        else:
            try:
                db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
                db.commit()
                flash("Category added.", "success")
                return redirect(url_for("admin.manage_categories"))
            except sqlite3.IntegrityError:
                error = "That category already exists."
    categories = db.execute(
        """SELECT c.id, c.name, COUNT(t.id) AS ticket_count
           FROM categories c LEFT JOIN tickets t ON t.category_id = c.id
           GROUP BY c.id ORDER BY c.name"""
    ).fetchall()
    return render_template(
        "admin/manage_categories.html", categories=categories,
        csrf_token=csrf_token(), error=error,
    )


@bp.post("/admin/categories/<int:category_id>/delete")
def delete_category(category_id):
    if require_admin() is None:
        return redirect("/login")
    require_csrf()
    db = get_db()
    used = db.execute(
        "SELECT COUNT(*) AS total FROM tickets WHERE category_id = ?", (category_id,)
    ).fetchone()["total"]
    if used:
        flash("A category with tickets cannot be removed.", "error")
    else:
        cursor = db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        db.commit()
        if cursor.rowcount == 0:
            abort(404)
        flash("Category removed.", "success")
    return redirect(url_for("admin.manage_categories"))
