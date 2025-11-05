from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_apscheduler import APScheduler
from datetime import datetime, timedelta

from models import db


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    # Default DB (overridden in tests)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:@localhost/landlord_db'
    if config:
        app.config.update(config)

    db.init_app(app)

    scheduler = APScheduler()
    scheduler.init_app(app)
    if not app.config.get('TESTING'):
        scheduler.start()

    # Lazy imports to avoid circular refs
    from models.tenant import Tenant
    from models.payment import Payment
    from models.reminder import Reminder

    try:
        from sevices.sms_service import send_sms
    except Exception:
        def send_sms(*args, **kwargs):
            print("[SMS disabled] Skipping SMS send (test/dev mode)")

    REMINDER_DAYS_BEFORE = 5

    @scheduler.task('cron', id='daily_reminder_job', hour=8)
    def generate_and_send_reminders():
        today = datetime.today().date()
        tenants = Tenant.query.filter_by(status='active').all()

        for tenant in tenants:
            if tenant.due_date:
                payment = Payment.query.filter_by(
                    tenant_id=tenant.tenant_id,
                    payment_status='paid'
                ).order_by(Payment.date_paid.desc()).first()

                if payment and payment.date_paid and payment.date_paid.month == today.month:
                    continue

                for days_before in range(REMINDER_DAYS_BEFORE, -1, -1):
                    reminder_date = tenant.due_date - timedelta(days=days_before)
                    if reminder_date == today:
                        existing = Reminder.query.filter_by(
                            tenant_id=tenant.tenant_id,
                            reminder_date=reminder_date
                        ).first()
                        if not existing:
                            message = f"Hello {tenant.name}, your rent of K{tenant.rent_amount} is due on {tenant.due_date}. Please pay to avoid penalties."
                            reminder = Reminder(
                                tenant_id=tenant.tenant_id,
                                message=message,
                                reminder_date=reminder_date,
                                status='pending'
                            )
                            db.session.add(reminder)
                            db.session.commit()

                        send_sms(tenant.phone, message)
                        reminder.status = 'sent'
                        db.session.commit()

        print(f"[{datetime.now()}] Daily reminders executed.")

    import routes.tenant_routes as tenant_routes
    import routes.payment_routes as payment_routes
    import routes.reminder_routes as reminder_routes

    app.register_blueprint(tenant_routes.tenant_bp)
    app.register_blueprint(payment_routes.payment_bp)
    app.register_blueprint(reminder_routes.reminder_bp)

    return app


# Default app instance for running the server
app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
