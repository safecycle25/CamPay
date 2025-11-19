from flask import Blueprint, request, jsonify
import numpy as np
from app import celery

recommendations = Blueprint('recommendations', __name__, url_prefix='/recommendations')

# Simulate a user-item interaction matrix
user_item_matrix = np.array([
    [1, 0, 1, 0, 0],
    [0, 1, 0, 1, 1],
    [1, 1, 0, 0, 0],
    [0, 0, 1, 1, 0],
])

# Simulate user and item data
users = [f'user{i}' for i in range(user_item_matrix.shape[0])]
items = [f'item{i}' for i in range(user_item_matrix.shape[1])]


def find_similar_users(user_index, user_item_matrix):
    target_user_vector = user_item_matrix[user_index]
    similarities = np.dot(user_item_matrix, target_user_vector)
    similar_users = np.argsort(similarities)[::-1]
    return similar_users

@celery.task
def fetch_recommendations_task(user_id):
    """Background task to generate recommendations."""
    try:
        user_index = users.index(user_id)
    except ValueError:
        return {"error": "User not found"}

    similar_users = find_similar_users(user_index, user_item_matrix)
    recommended_items = []

    for user_idx in similar_users:
        if user_idx != user_index:
            their_items = set(np.where(user_item_matrix[user_idx] == 1)[0])
            my_items = set(np.where(user_item_matrix[user_index] == 1)[0])
            new_items = their_items - my_items
            recommended_items.extend([items[i] for i in new_items])

    return {
        "user_id": user_id,
        "recommended_user_index": [users[i] for i in similar_users],
        "recommendations": list(set(recommended_items))
    }

@recommendations.route('/fetch', methods=['POST'])
def fetch_recommendations():
    data = request.get_json()

    if not data or 'user_id' not in data:
        return jsonify({"error": "Invalid input"}), 400

    task = fetch_recommendations_task.delay(data['user_id'])

    return jsonify({"task_id": task.id, "status_url": f"/recommendations/fetch/status/{task.id}"}), 202

@recommendations.route('/fetch/status/<task_id>')
def task_status(task_id):
    task = fetch_recommendations_task.AsyncResult(task_id)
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
        response = {
            'state': task.state,
            'status': str(task.info),
        }
    return jsonify(response)
