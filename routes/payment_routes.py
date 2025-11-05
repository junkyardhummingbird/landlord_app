from flask import Blueprint, request, jsonify
from models import db
from models.payment import Payment
from models.tenant import Tenant
from datetime import datetime, date, timedelta
import calendar

payment_bp = Blueprint('payment_bp', __name__)


# ---------------------------
# Existing endpoints (kept)
# ---------------------------
@payment_bp.route('/payments', methods=['POST'])
def add_payment():
    data = request.get_json()
    try:
        tenant = Tenant.query.get(data['tenant_id'])
        if not tenant:
            return jsonify({'error': 'Tenant not found'}), 404

        payment = Payment(
            tenant_id=data['tenant_id'],
            month=data.get('month'),
            amount_paid=data.get('amount_paid'),
            date_paid=datetime.strptime(data['date_paid'], '%Y-%m-%d').date() if data.get('date_paid') else None,
            payment_status='paid' if data.get('date_paid') else data.get('payment_status', 'unpaid')
        )
        db.session.add(payment)
        db.session.commit()

        return jsonify({'message': f'Payment recorded for {tenant.name}'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@payment_bp.route('/payments', methods=['GET'])
def get_all_payments():
    payments = Payment.query.all()
    result = [
        {
            'payment_id': p.payment_id,
            'tenant_id': p.tenant_id,
            'tenant_name': p.tenant.name if p.tenant else None,
            'month': p.month,
            'amount_paid': str(p.amount_paid),
            'date_paid': p.date_paid.strftime('%Y-%m-%d') if p.date_paid else None,
            'status': p.payment_status
        }
        for p in payments
    ]
    return jsonify(result), 200


@payment_bp.route('/payments/tenant/<int:tenant_id>', methods=['GET'])
def get_tenant_payments(tenant_id):
    payments = Payment.query.filter_by(tenant_id=tenant_id).order_by(Payment.date_paid.desc()).all()
    if not payments:
        return jsonify({'message': 'No payments found for this tenant'}), 404

    result = [
        {
            'payment_id': p.payment_id,
            'month': p.month,
            'amount_paid': str(p.amount_paid),
            'date_paid': p.date_paid.strftime('%Y-%m-%d') if p.date_paid else None,
            'status': p.payment_status
        }
        for p in payments
    ]
    return jsonify(result), 200


@payment_bp.route('/payments/<int:payment_id>', methods=['PUT'])
def update_payment(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    data = request.get_json()
    try:
        payment.amount_paid = data.get('amount_paid', payment.amount_paid)
        if 'date_paid' in data and data.get('date_paid'):
            payment.date_paid = datetime.strptime(data['date_paid'], '%Y-%m-%d').date()
        payment.payment_status = data.get('payment_status', payment.payment_status)
        db.session.commit()
        return jsonify({'message': 'Payment updated successfully!'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@payment_bp.route('/payments/<int:payment_id>', methods=['DELETE'])
def delete_payment(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    try:
        db.session.delete(payment)
        db.session.commit()
        return jsonify({'message': 'Payment deleted successfully!'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


# ---------------------------
# Improved late check
# (can be run as a cron job or scheduled task)
# ---------------------------
@payment_bp.route('/payments/check-late', methods=['GET'])
def check_late_payments():
    """
    Improved logic:
    - For each tenant, consider their typical due day (tenant.due_date.day).
    - If the current month due date passed and there is no 'paid' Payment for that tenant for that month,
      make a late entry (update payment_status to 'late' for relevant Payment rows or create unpaid marker).
    """
    today = date.today()
    tenants = Tenant.query.all()

    updated = 0
    for tenant in tenants:
        if not tenant.due_date:
            continue
        due_day = tenant.due_date.day

        # build this month's due date
        this_month_due = date(today.year, today.month, min(due_day, calendar.monthrange(today.year, today.month)[1]))

        # if due date already passed this month, check payments for this month
        if today > this_month_due:
            # find any payment with date_paid in this month
            payments_this_month = Payment.query.filter(
                Payment.tenant_id == tenant.tenant_id
            ).all()

            paid_this_month = False
            for p in payments_this_month:
                if p.date_paid:
                    if p.date_paid.year == today.year and p.date_paid.month == today.month:
                        paid_this_month = True
                        break

            if not paid_this_month:
                # mark unpaid payments as 'late' for that tenant which are unpaid and have no date_paid
                unpaid = Payment.query.filter_by(tenant_id=tenant.tenant_id, payment_status='unpaid').all()
                for u in unpaid:
                    u.payment_status = 'late'
                    updated += 1

    if updated > 0:
        db.session.commit()
    return jsonify({'message': 'Late check complete', 'rows_updated': updated}), 200


# ---------------------------
# NEW: Timeline endpoint
# Returns for N months for a tenant the due_date, paid_date, and status.
# Frontend uses this for calendar/timeline UI.
# ---------------------------
@payment_bp.route('/payments/tenant/<int:tenant_id>/timeline', methods=['GET'])
def tenant_payment_timeline(tenant_id):
    """
    Query params:
      months (int) - how many months back to include (default 6)
      future_months (int) - optionally include upcoming months (default 0)
    Response:
      [
        {
          "year": 2025,
          "month": 10,
          "label": "Oct 2025",
          "due_date": "2025-10-05",
          "paid_date": "2025-10-03",   # null if not paid
          "status": "paid" | "late" | "unpaid" | "upcoming",
          "amount_paid": "3500.00"    # null if not paid
        }, ...
      ]
    """
    months = int(request.args.get('months', 6))
    future_months = int(request.args.get('future_months', 0))

    tenant = Tenant.query.get_or_404(tenant_id)

    # Map existing payments by year-month (YYYY-MM) for quick lookup
    payments = Payment.query.filter_by(tenant_id=tenant_id).all()
    payments_map = {}
    for p in payments:
        if p.date_paid:
            key = f"{p.date_paid.year:04d}-{p.date_paid.month:02d}"
            # If multiple payments exist in same month, pick the earliest date_paid or sum if desired
            if key not in payments_map or (p.date_paid and p.date_paid < payments_map[key]['date_paid']):
                payments_map[key] = {
                    'date_paid': p.date_paid,
                    'amount_paid': str(p.amount_paid) if p.amount_paid is not None else None,
                    'status': p.payment_status
                }
        else:
            # if no date_paid, we can also consider p.month string - skip for now
            pass

    today = date.today()
    timeline = []

    # generate past months
    for i in range(months - 1, -1, -1):
        # compute target year/month
        y = (today.year * 12 + today.month - 1)  # month index base-0
        target_index = y - i
        year = target_index // 12
        month = target_index % 12 + 1

        # determine due_date using tenant.due_date.day if set; otherwise use 1st of month
        if tenant.due_date:
            day = min(tenant.due_date.day, calendar.monthrange(year, month)[1])
        else:
            day = 1
        due_date = date(year, month, day)

        key = f"{year:04d}-{month:02d}"
        paid_info = payments_map.get(key)
        if paid_info:
            status = paid_info.get('status') or 'paid'
            paid_date_str = paid_info['date_paid'].strftime('%Y-%m-%d') if paid_info['date_paid'] else None
            amount_paid = paid_info.get('amount_paid')
        else:
            # if due_date in past -> unpaid or late
            if date.today() < due_date:
                status = 'upcoming'
            else:
                status = 'unpaid'  # frontend can show this as late if today > due_date
            paid_date_str = None
            amount_paid = None

        timeline.append({
            'year': year,
            'month': month,
            'label': f"{calendar.month_name[month][:3]} {year}",
            'due_date': due_date.strftime('%Y-%m-%d'),
            'paid_date': paid_date_str,
            'status': status,
            'amount_paid': amount_paid
        })

    # optionally include future months
    for j in range(1, future_months + 1):
        # compute future months after today
        future_month = today.month + j
        future_year = today.year + (future_month - 1) // 12
        future_month = ((future_month - 1) % 12) + 1

        if tenant.due_date:
            day = min(tenant.due_date.day, calendar.monthrange(future_year, future_month)[1])
        else:
            day = 1
        due_date = date(future_year, future_month, day)

        timeline.append({
            'year': future_year,
            'month': future_month,
            'label': f"{calendar.month_name[future_month][:3]} {future_year}",
            'due_date': due_date.strftime('%Y-%m-%d'),
            'paid_date': None,
            'status': 'upcoming',
            'amount_paid': None
        })

    return jsonify(timeline), 200
