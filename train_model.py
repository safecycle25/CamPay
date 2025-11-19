import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

# Sample data: [amount, number_of_items]
data = np.array([
    [100, 1],
    [200, 2],
    [150, 1],
    [5000, 1], # Potential fraud
    [120, 1],
    [180, 2],
    [20, 5] # Potential fraud
])

# Create and train the Isolation Forest model
model = IsolationForest(contamination=0.2, random_state=42)
model.fit(data)

# Save the trained model to a file
joblib.dump(model, 'fraud_detection_model.joblib')

print("Model trained and saved to fraud_detection_model.joblib")
