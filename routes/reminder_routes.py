from flask import Blueprint, request, jsonify
from models import db
from models.reminder import Reminder
from models.tenant import Tenant
from models.payment import Payment
from datetime import datetime, timedelta

reminder_bp = Blueprint('reminder_bp', __name__)

# View reminders
@reminder_bp.route('/reminders', methods=['GET'])
def get_reminders():
    reminders = Reminder.query.all()
    result = [
        {
            "id": r.reminder_id,
            "tenant": r.tenant.name,
            "message": r.message,
            "reminder_date": r.reminder_date.strftime("%Y-%m-%d"),
            "status": r.status
        } for r in reminders
    ]
    return jsonify(result)

# Mark reminder as sent
@reminder_bp.route('/reminder/<int:reminder_id>/mark_sent', methods=['PUT'])
def mark_reminder_sent(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    reminder.status = 'sent'
    db.session.commit()
    return jsonify({"message": f"Reminder {reminder_id} marked as sent."})

# Create a manual reminder
@reminder_bp.route('/reminders', methods=['POST'])
def create_reminder():
    data = request.get_json()
    tenant_id = data.get('tenant_id')
    message = data.get('message')
    reminder_date = datetime.strptime(data.get('reminder_date'), "%Y-%m-%d").date()

    reminder = Reminder(
        tenant_id=tenant_id,
        message=message,
        reminder_date=reminder_date,
        status='pending'
    )
    db.session.add(reminder)
    db.session.commit()
    return jsonify({"message": "Reminder created successfully!"})

# Generate reminders (improved version with payment check)
REMINDER_DAYS_BEFORE = 5

@reminder_bp.route('/generate_reminders', methods=['POST'])
def generate_reminders():
    tenants = Tenant.query.filter_by(status='active').all()
    today = datetime.today().date()
    reminders_created = 0

    for tenant in tenants:
        if not tenant.due_date:
            continue

        # skip if already paid this month
        payment = Payment.query.filter_by(tenant_id=tenant.tenant_id, payment_status='paid').order_by(Payment.date_paid.desc()).first()
        if payment and payment.date_paid and payment.date_paid.month == today.month and payment.date_paid.year == today.year:
            continue

        for days_before in range(REMINDER_DAYS_BEFORE, -1, -1):
            reminder_date = tenant.due_date - timedelta(days=days_before)
            if reminder_date >= today:
                existing = Reminder.query.filter_by(tenant_id=tenant.tenant_id, reminder_date=reminder_date).first()
                if not existing:
                    message = f"Hello {tenant.name}, your rent of K{tenant.rent_amount} is due on {tenant.due_date}. Please pay to avoid penalties."
                    reminder = Reminder(
                        tenant_id=tenant.tenant_id,
                        message=message,
                        reminder_date=reminder_date,
                        status='pending'
                    )
                    db.session.add(reminder)
                    reminders_created += 1

    db.session.commit()
    return jsonify({"message": f"{reminders_created} reminders generated."})
