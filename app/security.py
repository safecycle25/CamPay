from flask import Blueprint, request, jsonify
from app.celery_app import celery
import numpy as np
import joblib

security = Blueprint('security', __name__, url_prefix='/security')

# Load our trained Isolation Forest model
model = joblib.load('fraud_detection_model.joblib')

@celery.task
def analyze_transaction_task(data):
    """Background task to run the fraud detection model."""
    # The model expects a 2D array with 2 features
    features = np.array([[data.get('amount', 0), len(data.get('items', []))]])

    # Predict will return 1 for inliers, -1 for outliers (anomalies)
    prediction = model.predict(features)
    is_fraudulent = prediction[0] == -1
    risk_score = float(model.decision_function(features)[0])

    return {
        'is_fraudulent': bool(is_fraudulent), 
        'risk_score': risk_score
    }

@security.route('/analyze', methods=['POST'])
def analyze_transaction():
    data = request.get_json()

    if not data or 'amount' not in data:
        return jsonify({"error": "Invalid input"}), 400

    task = analyze_transaction_task.delay(data)

    return jsonify({"task_id": task.id, "status_url": f"/security/analyze/status/{task.id}"}), 202

@security.route('/analyze/status/<task_id>')
def task_status(task_id):
    task = analyze_transaction_task.AsyncResult(task_id)
    if task.state == 'PENDING':
        response = {
            'state': task.state,
            'status': 'Pending...'
        }
    elif task.state != 'FAILURE':
        response = {
            'state': task.state,
            'result': task.info,
        }
    else:
        # something went wrong in the background job
        response = {
            'state': task.state,
            'status': str(task.info),  # this is the exception raised
        }
    return jsonify(response)
