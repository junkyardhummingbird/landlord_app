from models import db

class Payment(db.Model):
    __tablename__ = 'payments'
    
    payment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False)
    month = db.Column(db.String(20), nullable=True)
    amount_paid = db.Column(db.Numeric(10, 2), nullable=True)
    date_paid = db.Column(db.Date, nullable=True)
    payment_status = db.Column(db.Enum('paid', 'unpaid', 'late', name='payment_status'), default='unpaid')
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    def __repr__(self):
        return f'<Payment {self.amount_paid} for Tenant {self.tenant_id}>'
