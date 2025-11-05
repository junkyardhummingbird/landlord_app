from flask import Blueprint, request, jsonify
from models import db
from models.tenant import Tenant
from models.payment import Payment
from models.reminder import Reminder
from datetime import datetime

tenant_bp = Blueprint('tenant_bp', __name__)

# 🟢 CREATE Tenant
@tenant_bp.route('/tenants', methods=['POST'])
def add_tenant():
    data = request.get_json()
    try:
        new_tenant = Tenant(
            name=data['name'],
            phone=data.get('phone'),
            email=data.get('email'),
            rent_amount=data['rent_amount'],
            due_date=datetime.strptime(data['due_date'], '%Y-%m-%d').date(),
            status='active'
        )
        db.session.add(new_tenant)
        db.session.commit()
        return jsonify({'message': 'Tenant added successfully!'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


# 🟠 READ all tenants
@tenant_bp.route('/tenants', methods=['GET'])
def get_tenants():
    tenants = Tenant.query.all()
    result = [
        {
            'tenant_id': t.tenant_id,
            'name': t.name,
            'phone': t.phone,
            'email': t.email,
            'rent_amount': str(t.rent_amount),
            'due_date': t.due_date.strftime('%Y-%m-%d') if t.due_date else None,
            'status': t.status
        }
        for t in tenants
    ]
    return jsonify(result), 200


# 🟣 READ single tenant
@tenant_bp.route('/tenants/<int:tenant_id>', methods=['GET'])
def get_tenant(tenant_id):
    tenant = Tenant.query.get_or_404(tenant_id)
    return jsonify({
        'tenant_id': tenant.tenant_id,
        'name': tenant.name,
        'phone': tenant.phone,
        'email': tenant.email,
        'rent_amount': str(tenant.rent_amount),
        'due_date': tenant.due_date.strftime('%Y-%m-%d') if tenant.due_date else None,
        'status': tenant.status
    })


# 🔵 UPDATE tenant
@tenant_bp.route('/tenants/<int:tenant_id>', methods=['PUT'])
def update_tenant(tenant_id):
    tenant = Tenant.query.get_or_404(tenant_id)
    data = request.get_json()
    try:
        tenant.name = data.get('name', tenant.name)
        tenant.phone = data.get('phone', tenant.phone)
        tenant.email = data.get('email', tenant.email)
        tenant.rent_amount = data.get('rent_amount', tenant.rent_amount)
        if 'due_date' in data:
            tenant.due_date = datetime.strptime(data['due_date'], '%Y-%m-%d').date()
        tenant.status = data.get('status', tenant.status)
        db.session.commit()
        return jsonify({'message': 'Tenant updated successfully!'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


# 🔴 DELETE tenant
@tenant_bp.route('/tenants/<int:tenant_id>', methods=['DELETE'])
def delete_tenant(tenant_id):
    tenant = Tenant.query.get_or_404(tenant_id)
    try:
        db.session.delete(tenant)
        db.session.commit()
        return jsonify({'message': 'Tenant deleted successfully!'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
