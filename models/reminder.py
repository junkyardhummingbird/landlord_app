from models import db

class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    reminder_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False)
    message = db.Column(db.Text, nullable=True)
    reminder_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum('pending', 'sent', name='reminder_status'), default='pending')
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    def __repr__(self):
        return f'<Reminder {self.message} for Tenant {self.tenant_id}>'
