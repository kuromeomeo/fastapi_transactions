# FastAPI, MongoDB, Redis Project

This project is a FastAPI-based web service with MongoDB for data storage and Redis for caching. It implements a simple transaction service that supports fraud detection and uses Redis Pub/Sub for message-based communication.

## Requirements

- Python 3.8+
- MongoDB
- Redis
- pytest
- FastAPI
- httpx (for testing)

## Running Tests with `pytest`

This project uses `pytest` for testing. To run the tests, follow these steps:

### 1. Install testing dependencies

**pip install pytest pytest-asyncio httpx**

### 2. Run the tests

You can run the tests using `pytest`:

**pytest**

To run specific tests, you can use:

**pytest tests/test_api.py::test_flood_transaction_limit**

## Endpoints

- **POST /transaction**: Create a transaction.
- **GET /totals**: Get the total transaction amounts for each user.
- **GET /transactions/history**: Get the transaction history for all users.
- **GET /transactions/history/{user_id}**: Get the transaction history for a specific user.
- **GET /transactions/failed**: Get failed transactions.
- **GET /transactions/failed/{user_id}**: Get failed transactions for a specific user.
- **GET /transactions/fraudulent**: Get fraudulent transactions.
- **GET /transactions/fraudulent/{user_id}**: Get fraudulent transactions for a specific user.
- **GET /transactions/{transaction_id}** looks up a transaction and its current status using the ID returned by `POST /transaction`. It returns `404` if no transaction matches.

Replace the example ID with the `transaction_id` from your `POST /transaction` response.

```sh
curl http://localhost:8000/transactions/507f1f77bcf86cd799439011
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
