from locust import HttpUser, task, between


class SyncMateApiUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def health_check(self):
        self.client.get("/health")

    @task(2)
    def predict_rent(self):
        self.client.post(
            "/predict_rent",
            json={
                "location": "Adyar, Chennai",
                "square_feet": 600,
                "bedrooms": 1,
                "bathrooms": 1.0,
                "room_type": "1BHK",
                "facilities": ["WiFi", "AC"],
                "lease_duration_months": 11,
            },
        )

    @task(1)
    def scan_listing(self):
        self.client.post(
            "/scan_listing",
            json={
                "title": "1BHK near Adyar",
                "description": "Furnished 1BHK with WiFi and AC near campus.",
                "price": 14000,
                "image_urls": [],
            },
        )
