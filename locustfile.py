# locustfile.py - Load Testing for Production Penguin API

from locust import HttpUser, task, between
import json
import random

class PenguinAPIUser(HttpUser):
    wait_time = between(1, 3)  # Wait 1-3 seconds between requests
    
    def on_start(self):
        """Called when a user starts - test health endpoint"""
        self.client.get("/health")
    
    @task(3)
    def predict_penguin_adelie(self):
        """Test Adelie penguin prediction (most common task)"""
        test_data = {
            "bill_length_mm": random.uniform(32.1, 46.0),
            "bill_depth_mm": random.uniform(15.5, 21.5),
            "flipper_length_mm": random.uniform(172, 210),
            "body_mass_g": random.uniform(2850, 4775),
            "year": random.choice([2007, 2008, 2009]),
            "sex": random.choice(["male", "female"]),
            "island": random.choice(["Torgersen", "Biscoe", "Dream"])
        }
        
        with self.client.post(
            "/predict",
            json=test_data,
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    result = response.json()
                    if "species" in result and "probability" in result:
                        response.success()
                    else:
                        response.failure(f"Invalid response format: {result}")
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"HTTP {response.status_code}")
    
    @task(2)
    def predict_penguin_chinstrap(self):
        """Test Chinstrap penguin prediction"""
        test_data = {
            "bill_length_mm": random.uniform(40.9, 58.0),
            "bill_depth_mm": random.uniform(16.4, 20.8),
            "flipper_length_mm": random.uniform(178, 212),
            "body_mass_g": random.uniform(2700, 4800),
            "year": random.choice([2007, 2008, 2009]),
            "sex": random.choice(["male", "female"]),
            "island": "Dream"  # Chinstrap penguins are typically on Dream island
        }
        
        self.client.post("/predict", json=test_data)
    
    @task(2)
    def predict_penguin_gentoo(self):
        """Test Gentoo penguin prediction"""
        test_data = {
            "bill_length_mm": random.uniform(40.9, 59.6),
            "bill_depth_mm": random.uniform(13.1, 17.3),
            "flipper_length_mm": random.uniform(203, 231),
            "body_mass_g": random.uniform(3950, 6300),
            "year": random.choice([2007, 2008, 2009]),
            "sex": random.choice(["male", "female"]),
            "island": "Biscoe"  # Gentoo penguins are typically on Biscoe island
        }
        
        self.client.post("/predict", json=test_data)
    
    @task(1)
    def check_health(self):
        """Health check endpoint"""
        self.client.get("/health")
    
    @task(1)
    def check_docs(self):
        """API documentation endpoint"""
        self.client.get("/docs")
    
    @task(1)
    def check_root(self):
        """Root endpoint"""
        self.client.get("/")