from flask import Blueprint, jsonify, render_template_string
from flask_login import login_required, current_user
import json
import qrcode, io, base64

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile/vc')
@login_required
def my_vc():
    # The VC is stored as a JSON string in the database
    vc_data = json.loads(current_user.vc)
    return jsonify(vc_data)

@user_bp.route('/vc/qr')
@login_required
def vc_qr():
    qr = qrcode.QRCode(box_size=10, border=4)
    # The VC is stored as a string, which is what add_data expects
    qr.add_data(current_user.vc)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0d1b2a", back_color="white")
    
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return render_template_string('''
    <h1>Your Paycaminoza ID</h1>
    <img src="data:image/png;base64,{{img}}" style="border:8px solid #0d1b2a; border-radius:16px;">
    <p>Scan with any Verifiable Credential wallet (e.g. Microsoft Authenticator, Trinsic, uPort)</p>
    <a href="/">← Back</a>
    ''', img=img_str)
