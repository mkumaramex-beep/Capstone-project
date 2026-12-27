import json
import os
import requests

class MockResponse:
    def __init__(self, data, status_code=200, headers=None):
        self._data = data
        self.status_code = status_code
        self.headers = headers if headers is not None else {}
        self.ok = 200 <= status_code < 300

    def json(self):
        return self._data

class MockTicketAPI:
    def __init__(self, data_path="data/ticket_store.json"):
        self.data_path = data_path
        if os.path.exists(data_path):
            with open(data_path, "r", encoding="utf-8") as f:
                self.tickets = json.load(f)
        else:
            self.tickets = []
        
        # State variables to track API calls and simulate deterministic behavior
        self.call_count = 0
        self.rate_limit_count = 0
        self.timeout_triggered = False

    def get(self, page=1, per_page=100, headers=None):
        self.call_count += 1
        
        # 1. Authentication Check
        if not headers or 'Authorization' not in headers or not headers['Authorization'].startswith('Bearer '):
            return MockResponse(None, status_code=401)

        # 2. Simulate 1 Timeout on the 5th call
        if self.call_count == 5 and not self.timeout_triggered:
            self.timeout_triggered = True
            raise requests.exceptions.Timeout("Simulated timeout")

        # 3. Simulate 9 Rate-Limits (429 status code)
        # We need 9 rate-limits. Let's trigger them on specific calls (e.g. calls 10, 15, 20, 25, 30, 35, 40, 45, 50).
        # Total retry wait time must be exactly 18 seconds. 18 / 9 = 2 seconds each.
        if self.rate_limit_count < 9 and self.call_count in [10, 15, 20, 25, 30, 35, 40, 45, 50]:
            self.rate_limit_count += 1
            return MockResponse(None, status_code=429, headers={"Retry-After": "2.0"})

        # 4. Generate standard page responses with duplicate rows injected
        # Python lists are 0-indexed, pages are typically 1-indexed
        start = (page - 1) * per_page
        end = start + per_page
        sliced_tickets = list(self.tickets[start:end])

        # Inject duplicates: We need to serve exactly 12 duplicates.
        # Let's inject 12 duplicate tickets on page 2 using the first 12 tickets from page 1
        if page == 2 and len(self.tickets) >= 12:
            duplicates = list(self.tickets[0:12])
            sliced_tickets = duplicates + sliced_tickets

        return MockResponse(sliced_tickets, status_code=200)
