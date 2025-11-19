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

*   `GET /`: Redirects to Google login for authentication.
*   `POST /add-data`: Adds encrypted data to the blockchain. Requires a JSON body with `id` and `amount` fields.
*   `POST /receive-block`: Receives a new block from a peer.
*   `POST /register-node`: Registers a new peer with the network.
*   `GET /get-chain`: Returns the entire blockchain.
*   `POST /stake`: Stakes an amount for a validator.
*   `POST /identity/verify-identity`: Verifies a digital identity and issues a verifiable credential.
*   `POST /identity/verify-national-id`: Simulates a call to a national identity system.
*   `POST /security/analyze`: Analyzes a transaction for fraud in the background.
*   `GET /security/analyze/status/<task_id>`: Returns the status of a fraud analysis task.

## Architecture

The PayCaminoza Chain is a Flask-based web application that combines several cutting-edge technologies:

*   **Blockchain:** A custom, file-based, Proof-of-Stake blockchain for immutable data storage.
*   **Digital Identity:** `didkit` is used to manage DIDs and VCs.
*   **Homomorphic Encryption:** The `phe` library is used to encrypt data before it is stored on the blockchain.
*   **P2P Networking:** A resilient, multi-region network on AWS is used for communication between nodes.
*   **AI:** Scikit-learn and Celery are used to power a background fraud detection model.
*   **Security:** A comprehensive security architecture that includes AWS WAF, IAM, and automated incident response.
