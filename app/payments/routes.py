from flask import Blueprint, request, url_for, redirect, flash, current_app
from payfast.client import PayFastClient
from ..models import db, Transaction, User, TransactionStatus, TransactionType
from flask_login import login_required, current_user
import uuid

payments_bp = Blueprint('payments', __name__)

@payments_bp.route('/deposit', methods=['GET', 'POST'])
@login_required
def deposit():
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount < 5.00:
                flash("Minimum deposit amount is R5.00.", "warning")
                return redirect(request.url)
        except ValueError:
            flash("Invalid amount specified.", "danger")
            return redirect(request.url)

        order_id = str(uuid.uuid4())
        
        pf = PayFastClient(
            merchant_id=current_app.config['PAYFAST_MERCHANT_ID'],
            merchant_key=current_app.config['PAYFAST_MERCHANT_KEY'],
            passphrase=current_app.config['PAYFAST_PASSPHRASE'],
            sandbox=current_app.config['PAYFAST_SANDBOX']
        )

        payment_url = pf.onetime.create_url(
            amount=amount,
            item_name=f"Paycaminoza Deposit for {current_user.username}",
            return_url=url_for('payments.deposit_return', _external=True),
            cancel_url=url_for('payments.deposit_cancel', _external=True),
            notify_url=url_for('payments.payfast_webhook', _external=True),
            m_payment_id=order_id,
            email_address=current_user.email,
            name_first=current_user.name or 'User'
        )

        # Create and save a pending transaction
        new_tx = Transaction(
            id=order_id, 
            user_id=current_user.id, 
            amount=amount, # This will be encrypted by the model
            status=TransactionStatus.PENDING, 
            type=TransactionType.DEPOSIT
        )
        db.session.add(new_tx)
        db.session.commit()

        return redirect(payment_url)

    # Simple deposit form
    return '''
    <!doctype html>
    <html>
        <head><title>Deposit</title></head>
        <body>
            <h1>Make a Deposit</h1>
            <form method=post>
                <input type="number" name="amount" placeholder="Amount in ZAR" min="5.00" step="0.01" required>
                <button type=submit>Deposit with PayFast</button>
            </form>
        </body>
    </html>
    '''

@payments_bp.route('/payfast/return')
def deposit_return():
    flash("Your payment was successful and is being processed!", "success")
    return redirect(url_for('main.index')) # Or a dashboard page

@payments_bp.route('/payfast/cancel')
def deposit_cancel():
    flash("Your payment was cancelled.", "info")
    return redirect(url_for('payments.deposit'))

@payments_bp.route('/payfast/webhook', methods=['POST'])
def payfast_webhook():
    pf = PayFastClient(
        merchant_id=current_app.config['PAYFAST_MERCHANT_ID'],
        merchant_key=current_app.config['PAYFAST_MERCHANT_KEY'],
        passphrase=current_app.config['PAYFAST_PASSPHRASE'],
        sandbox=current_app.config['PAYFAST_SANDBOX']
    )

    # Verify the notification
    if not pf.notification.verify(request.form):
        return "Invalid notification", 400
    
    # Process the notification
    order_id = request.form.get('m_payment_id')
    payment_status = request.form.get('payment_status')

    tx = Transaction.query.get(order_id)

    if tx and tx.status == TransactionStatus.PENDING and payment_status == 'COMPLETE':
        tx.status = TransactionStatus.COMPLETED
        # The balance is homomorphically encrypted, so this addition works automatically!
        tx.user.balance += tx.amount 
        db.session.commit()
        # Here you could also trigger the async fraud detection task

    return "OK", 200

@payments_bp.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    if request.method == 'POST':
        amount = float(request.form['amount'])
        if amount > current_user.balance:
            flash("Insufficient balance")
            return redirect(request.url)
        if amount < 50:
            flash("Minimum R50")
            return redirect(request.url)

        # Mark as pending
        tx = Transaction(
            user_id=current_user.id, amount=-amount,
            type=TransactionType.WITHDRAWAL, status=TransactionStatus.PENDING
        )
        db.session.add(tx)
        db.session.commit()

        # PayFast Payout (sandbox works same)
        import requests, hashlib
        data = {
            "merchant_id": current_app.config['PAYFAST_MERCHANT_ID'],
            "merchant_key": current_app.config['PAYFAST_MERCHANT_KEY'],
            "amount": f"{amount:.2f}",
            "beneficiary": request.form['bank_name'],
            "account_number": request.form['account_number'],
            "account_type": request.form['account_type'],
            "reference": str(tx.id)
        }
        # Real payout endpoint
        r = requests.post("https://api.payfast.co.za/payouts", data=data)
        if r.status_code == 200:
            tx.status = TransactionStatus.COMPLETED
            current_user.balance -= amount  # auto-encrypts
            db.session.commit()
            flash("Withdrawal sent! 1–3 days to bank")
        else:
            tx.status = TransactionStatus.FAILED
            db.session.commit()
            flash("Payout failed – contact support")
        return redirect("/dashboard") # A dashboard would be a good next feature

    return '''
    <form method=post>
        <input type=number name=amount placeholder="Amount" min=50 step=0.01 required><br>
        <input type=text name=bank_name placeholder="Bank name" required><br>
        <input type=text name=account_number placeholder="Account number" required><br>
        <select name=account_type><option>Cheque</option><option>Savings</option></select><br>
        <button>Withdraw to Bank</button>
    </form>
    '''
