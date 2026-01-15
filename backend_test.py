import requests
import sys
import json
from datetime import datetime

class GucciAppStoreAPITester:
    def __init__(self, base_url="https://gucci-apk-store.preview.emergentagent.com"):
        self.base_url = base_url
        self.tokens = {}
        self.test_data = {}
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, files=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                if files:
                    # Remove Content-Type for file uploads
                    test_headers.pop('Content-Type', None)
                    response = requests.post(url, files=files, headers=test_headers)
                else:
                    response = requests.post(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    print(f"   Response: {response.json()}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_categories(self):
        """Test categories endpoint"""
        success, response = self.run_test(
            "Get Categories",
            "GET",
            "categories",
            200
        )
        if success:
            self.test_data['categories'] = response
        return success

    def test_user_registration(self):
        """Test user registration"""
        test_users = [
            {
                "email": f"testuser_{datetime.now().strftime('%H%M%S')}@test.com",
                "password": "TestPass123!",
                "name": "Test User",
                "role": "user"
            },
            {
                "email": f"testdev_{datetime.now().strftime('%H%M%S')}@test.com",
                "password": "TestPass123!",
                "name": "Test Developer",
                "role": "developer"
            }
        ]

        for user_data in test_users:
            success, response = self.run_test(
                f"Register {user_data['role']}",
                "POST",
                "auth/register",
                200,
                data=user_data
            )
            if success:
                self.tokens[user_data['role']] = response.get('access_token')
                self.test_data[f"{user_data['role']}_data"] = response.get('user')
                print(f"   Token stored for {user_data['role']}")

        return len(self.tokens) > 0

    def test_admin_login(self):
        """Test admin login with provided credentials"""
        # Try different possible password variations for Guc...010
        possible_passwords = [
            "Gucci2010",
            "Guc2010", 
            "Gucci010",
            "Guc...010"
        ]
        
        for password in possible_passwords:
            success, response = self.run_test(
                f"Admin Login (trying {password})",
                "POST",
                "auth/login",
                200,
                data={
                    "email": "gucci2010@gmail.com",
                    "password": password
                }
            )
            if success:
                self.tokens['admin'] = response.get('access_token')
                self.test_data['admin_data'] = response.get('user')
                print(f"   ✅ Admin login successful with password: {password}")
                return True
            
        print("   ❌ Admin login failed with all password attempts")
        return False

    def test_user_login(self):
        """Test user login"""
        if 'user_data' not in self.test_data:
            return False
            
        user_data = self.test_data['user_data']
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": user_data['email'],
                "password": "TestPass123!"
            }
        )
        return success

    def test_get_me(self):
        """Test get current user endpoint"""
        if 'user' not in self.tokens:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["user"]}'}
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            headers=headers
        )
        return success

    def test_apps_endpoints(self):
        """Test app listing endpoints"""
        endpoints = [
            ("Get All Apps", "apps"),
            ("Get Featured Apps", "apps/featured"),
            ("Get Top Apps", "apps/top"),
            ("Get New Apps", "apps/new")
        ]
        
        results = []
        for name, endpoint in endpoints:
            success, response = self.run_test(name, "GET", endpoint, 200)
            results.append(success)
            if success and endpoint == "apps":
                self.test_data['apps'] = response
                
        return all(results)

    def test_developer_create_app(self):
        """Test developer app creation"""
        if 'developer' not in self.tokens:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["developer"]}'}
        app_data = {
            "name": f"Test App {datetime.now().strftime('%H%M%S')}",
            "description": "This is a test app created by automated testing",
            "category": "games",
            "version": "1.0.0",
            "developer_name": "Test Developer"
        }
        
        success, response = self.run_test(
            "Create Developer App",
            "POST",
            "developer/apps",
            200,
            data=app_data,
            headers=headers
        )
        
        if success:
            self.test_data['created_app'] = response
            print(f"   Created app ID: {response.get('id')}")
            
        return success

    def test_developer_get_apps(self):
        """Test get developer apps"""
        if 'developer' not in self.tokens:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["developer"]}'}
        success, response = self.run_test(
            "Get Developer Apps",
            "GET",
            "developer/apps",
            200,
            headers=headers
        )
        return success

    def test_app_detail(self):
        """Test app detail endpoint"""
        if 'created_app' not in self.test_data:
            return False
            
        app_id = self.test_data['created_app']['id']
        success, response = self.run_test(
            "Get App Detail",
            "GET",
            f"apps/{app_id}",
            200
        )
        return success

    def test_admin_pending_apps(self):
        """Test admin get pending apps"""
        if 'admin' not in self.tokens:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["admin"]}'}
        success, response = self.run_test(
            "Get Pending Apps (Admin)",
            "GET",
            "admin/apps/pending",
            200,
            headers=headers
        )
        
        if success:
            self.test_data['pending_apps'] = response
            
        return success

    def test_admin_approve_app(self):
        """Test admin app approval"""
        if 'admin' not in self.tokens or 'created_app' not in self.test_data:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["admin"]}'}
        app_id = self.test_data['created_app']['id']
        
        success, response = self.run_test(
            "Approve App (Admin)",
            "POST",
            f"admin/apps/{app_id}/approve",
            200,
            headers=headers
        )
        return success

    def test_admin_get_users(self):
        """Test admin get all users"""
        if 'admin' not in self.tokens:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["admin"]}'}
        success, response = self.run_test(
            "Get All Users (Admin)",
            "GET",
            "admin/users",
            200,
            headers=headers
        )
        
        if success:
            self.test_data['all_users'] = response
            
        return success

    def test_app_download(self):
        """Test app download"""
        if 'created_app' not in self.test_data:
            return False
            
        app_id = self.test_data['created_app']['id']
        success, response = self.run_test(
            "Download App",
            "POST",
            f"apps/{app_id}/download",
            200
        )
        return success

    def test_app_favorite(self):
        """Test app favorite toggle"""
        if 'user' not in self.tokens or 'created_app' not in self.test_data:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["user"]}'}
        app_id = self.test_data['created_app']['id']
        
        success, response = self.run_test(
            "Toggle App Favorite",
            "POST",
            f"apps/{app_id}/favorite",
            200,
            headers=headers
        )
        return success

    def test_create_review(self):
        """Test review creation"""
        if 'user' not in self.tokens or 'created_app' not in self.test_data:
            return False
            
        headers = {'Authorization': f'Bearer {self.tokens["user"]}'}
        app_id = self.test_data['created_app']['id']
        
        review_data = {
            "app_id": app_id,
            "rating": 5,
            "comment": "Great app! Works perfectly."
        }
        
        success, response = self.run_test(
            "Create Review",
            "POST",
            "reviews",
            200,
            data=review_data,
            headers=headers
        )
        
        if success:
            self.test_data['created_review'] = response
            
        return success

    def test_get_reviews(self):
        """Test get app reviews"""
        if 'created_app' not in self.test_data:
            return False
            
        app_id = self.test_data['created_app']['id']
        success, response = self.run_test(
            "Get App Reviews",
            "GET",
            f"reviews/{app_id}",
            200
        )
        return success

def main():
    print("🚀 Starting Gucci App Store API Testing...")
    print("=" * 60)
    
    tester = GucciAppStoreAPITester()
    
    # Test sequence
    test_sequence = [
        ("Categories", tester.test_categories),
        ("User Registration", tester.test_user_registration),
        ("Admin Login", tester.test_admin_login),
        ("User Login", tester.test_user_login),
        ("Get Current User", tester.test_get_me),
        ("Apps Endpoints", tester.test_apps_endpoints),
        ("Developer Create App", tester.test_developer_create_app),
        ("Developer Get Apps", tester.test_developer_get_apps),
        ("App Detail", tester.test_app_detail),
        ("Admin Pending Apps", tester.test_admin_pending_apps),
        ("Admin Approve App", tester.test_admin_approve_app),
        ("Admin Get Users", tester.test_admin_get_users),
        ("App Download", tester.test_app_download),
        ("App Favorite", tester.test_app_favorite),
        ("Create Review", tester.test_create_review),
        ("Get Reviews", tester.test_get_reviews)
    ]
    
    print(f"\n📋 Running {len(test_sequence)} test categories...")
    
    for test_name, test_func in test_sequence:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            if not result:
                print(f"⚠️  {test_name} had issues - continuing with other tests")
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
    
    # Print final results
    print(f"\n{'='*60}")
    print(f"📊 Final Results:")
    print(f"   Tests Run: {tester.tests_run}")
    print(f"   Tests Passed: {tester.tests_passed}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "No tests run")
    
    # Print stored data summary
    print(f"\n📋 Test Data Summary:")
    for key, value in tester.test_data.items():
        if isinstance(value, list):
            print(f"   {key}: {len(value)} items")
        elif isinstance(value, dict):
            print(f"   {key}: {value.get('name', value.get('email', 'object'))}")
        else:
            print(f"   {key}: {value}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())