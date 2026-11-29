# backend/services/ticket_service.py
import json
import time
from datetime import datetime
from models import db
from models.ticket import Ticket
from models.user import User

def create_new_ticket(data, user_email):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    try:
        new_ticket = Ticket(
            title=data.get('title'),
            description=data.get('description'),
            location=data.get('location'),
            priority=data.get('priority', 'Medium Priority'),
            status='Open',
            image_url=data.get('image_url'),
            assigned_to=data.get('assigned_to'),
            user_id=user.id
        )
        db.session.add(new_ticket)
        db.session.commit()
        return {
            "success": True,
            "message": "Ticket created successfully",
            "ticket_id": new_ticket.id,
            "ticket": new_ticket.to_dict()
        }, 201
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500


def get_ticket_by_id(ticket_id, user_email):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    return {"success": True, "ticket": ticket}, 200


def resolve_ticket(ticket_id, user_email):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    ticket.status = 'Resolved'
    ticket.resolved_date = datetime.utcnow()

    try:
        db.session.commit()
        return {"success": True, "message": "Ticket marked as resolved"}, 200
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500


def get_ticket_stats():
    try:
        total = Ticket.query.count()
        active = Ticket.query.filter(Ticket.status.in_(['Open', 'Assigned', 'In Progress'])).count()
        resolved = Ticket.query.filter_by(status='Resolved').count()

        # Dynamic average resolution/response time calculation
        resolved_tickets = Ticket.query.filter(
            Ticket.resolved_date.isnot(None),
            Ticket.reported_date.isnot(None)
        ).all()

        if resolved_tickets:
            total_seconds = sum(
                max(0, (t.resolved_date - t.reported_date).total_seconds())
                for t in resolved_tickets
            )
            avg_seconds = total_seconds / len(resolved_tickets)

            if avg_seconds < 60:
                avg_response = "< 1m"
            elif avg_seconds < 3600:
                avg_response = f"{int(round(avg_seconds / 60))}m"
            elif avg_seconds < 86400:
                avg_response = f"{round(avg_seconds / 3600, 1)}h"
            else:
                avg_response = f"{round(avg_seconds / 86400, 1)}d"
        else:
            avg_response = "N/A"

        return {
            "success": True,
            "active": active,
            "resolved": resolved,
            "total": total,
            "avg_response": avg_response
        }, 200
    except Exception as e:
        return {"success": False, "error": str(e)}, 500


def escalate_ticket(ticket_id, user_email):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    ticket.priority = 'Urgent Priority'

    try:
        db.session.commit()
        return {"success": True, "message": "Ticket escalated successfully"}, 200
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500


def submit_ticket_feedback(ticket_id, user_email, feedback_text, rating=None):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    ticket.feedback_text = feedback_text
    if rating is not None:
        ticket.feedback_rating = int(rating)

    try:
        db.session.commit()
        return {
            "success": True,
            "message": "Feedback submitted successfully",
            "feedback_text": ticket.feedback_text,
            "feedback_rating": ticket.feedback_rating
        }, 200
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500


def add_ticket_comment(ticket_id, user_email, text):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    if not text or not text.strip():
        return {"success": False, "error": "Comment cannot be empty"}, 400

    try:
        comments = json.loads(ticket.comments_json) if ticket.comments_json else []
    except Exception:
        comments = []

    new_comment = {
        "id": int(time.time() * 1000),
        "sender": user.name,
        "role": user.role,
        "email": user.email,
        "text": text.strip(),
        "time": datetime.utcnow().strftime("%H:%M")
    }
    comments.append(new_comment)
    ticket.comments_json = json.dumps(comments)

    try:
        db.session.commit()
        return {"success": True, "comment": new_comment, "comments": comments}, 201
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500


def update_ticket_status(ticket_id, new_status, user_email, assigned_to=None):
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return {"success": False, "error": "User not found"}, 404

    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"success": False, "error": "Ticket not found"}, 404

    if new_status:
        ticket.status = new_status
        if new_status == 'Resolved':
            ticket.resolved_date = datetime.utcnow()

    if assigned_to is not None:
        ticket.assigned_to = assigned_to

    try:
        db.session.commit()
        return {
            "success": True,
            "message": f"Status updated to {ticket.status}",
            "ticket": ticket.to_dict()
        }, 200
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}, 500