from models import db

class Tenant(db.Model):
    __tablename__ = 'tenants'
    
    tenant_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    rent_amount = db.Column(db.Numeric(10, 2), nullable=False)
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.Enum('active', 'inactive', name='tenant_status'), default='active')
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    is_due = db.Column(db.Boolean, default=False)
    
    # Relationships
    payments = db.relationship('Payment', backref='tenant', lazy=True, passive_deletes=True)
    reminders = db.relationship('Reminder', backref='tenant', lazy=True, passive_deletes=True)
    
    def __repr__(self):
        return f'<Tenant {self.name}>'
