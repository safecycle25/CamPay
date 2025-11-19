# PayCaminoza Chain

PayCaminoza Chain is a decentralized, AI-powered payment and identity verification system. It leverages a custom blockchain, decentralized identifiers (DIDs), and verifiable credentials (VCs) to provide a secure and private way to manage digital identity and transactions.

## Features

*   **Digital Identity:** Manage your digital identity using DIDs and VCs, powered by `didkit`.
*   **Immutable Data Storage:** All data is stored on a persistent, file-based, Proof-of-Stake blockchain.
*   **Privacy:** Homomorphic encryption is used to protect the privacy of data stored on the blockchain.
*   **Decentralized Architecture:** The system uses a resilient, multi-region network on AWS for communication between nodes.
*   **Interoperability:** Includes a simulated integration with a national identity system.
*   **AI-Enhanced Security:** An AI model is used to detect fraudulent transactions in the background using Celery.
*   **Audit Trail:** A robust logging mechanism provides a detailed audit trail of all blockchain operations.
*   **Threat Intelligence:** Integrates with an external threat feed to identify and block malicious actors.
*   **Endpoint Protection:** Uses AWS WAF to protect against common web exploits.
*   **Zero Trust Architecture:** Enforces MFA and manages IAM roles to ensure that only authorized users have access to sensitive resources.
*   **Incident Response:** Automatically responds to security threats in AWS.
*   **Supply Chain Security:** Validates API calls to protect against unauthorized access.

## Running the Application

1.  **Activate the virtual environment:**

    ```bash
    source .venv/bin/activate
    ```

2.  **Start the Celery worker:**

    ```bash
    celery -A app.celery_app.celery worker --loglevel=info
    ```

3.  **Run the Flask application:**

    ```bash
    flask run
    ```

## API Endpoints

The API is organized into several blueprints for clarity.

### Main
*   `GET /`: The main landing page for the application.
*   `GET /health`: A simple health check endpoint that returns `{\"status\": \"ok\"}`.

### Authentication (`/auth`)
*   `GET /auth/login`: Initiates the login process (redirects to Google OAuth).
*   `POST /auth/signup`: Creates a new user. Expects `username`, `email`, and `password`. On success, it also generates a `did:key` and a "Verified Human" Verifiable Credential for the user.
*   `GET /auth/logout`: Logs the current user out.

### Payments (`/payments`)
*   `GET, POST /payments/deposit`:
    *   `GET`: Displays a form to deposit funds.
    *   `POST`: Initiates a deposit via PayFast. Expects an `amount`.
*   `GET, POST /payments/withdraw`:
    *   `GET`: Displays a form to withdraw funds to a South African bank account.
    *   `POST`: Initiates a withdrawal (payout) via PayFast. Expects `amount`, `bank_name`, `account_number`, and `account_type`.
*   `POST /payments/payfast/webhook`: Webhook endpoint for receiving notifications from PayFast to confirm transaction status.

### User (`/user`)
*   `GET /user/profile/vc`: Returns the logged-in user's Verifiable Credential as a JSON object.
*   `GET /user/vc/qr`: Displays a QR code representation of the user's Verifiable Credential, scannable by any compliant wallet app.

### AI & Security (`/security`, `/identity`)
*   `POST /identity/verify-identity`: Verifies a digital identity and issues a verifiable credential.
*   `POST /security/analyze`: (Internal) Analyzes a transaction for fraud in the background.
*   `GET /security/analyze/status/<task_id>`: Returns the status of a fraud analysis task.

## Architecture

The PayCaminoza Chain is a Flask-based web application that combines several cutting-edge technologies:

*   **Blockchain:** A custom, file-based, Proof-of-Stake blockchain for immutable data storage.
*   **Digital Identity:** `didkit` is used to manage DIDs and VCs.
*   **Homomorphic Encryption:** The `phe` library is used to encrypt data before it is stored on the blockchain.
*   **P2P Networking:** A resilient, multi-region network on AWS is used for communication between nodes.
*   **AI:** Scikit-learn and Celery are used to power a background fraud detection model.
*   **Security:** A comprehensive security architecture that includes AWS WAF, IAM, and automated incident response.
