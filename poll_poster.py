import requests
import json

BASE_URL = "http://127.0.0.1:8000/applications/applications"
HEADERS = {"uid": "f1c853c6-33b1-4c9c-9bb3-7862117g"}


def create_application():
    """POST - Create new loan application"""
    print("\n--- Create New Loan Application ---")

    req = {
        "applicant_name": "sudha",
        "applicant_income": 8000,
        "amount": 15000,
        "term_months": 24,
        "loan_type": "personal",
        "metadata": {
            "purpose": "debt_consolidation",
            "employer": "TechCorp"
        }
    }
    response = requests.post(BASE_URL, json=req, headers=HEADERS)
    print("\nStatus Code:", response.status_code)
    try:
        res = response.json()
        print("Response:", json.dumps(res, indent=2))
    except Exception:
        print("Raw response:", response.text)


def list_applications():
    """GET - List all loan applications"""
    print("\n--- Get All Applications ---")
    url = f"{BASE_URL}?status=approved&limit=5"
    url = f"{BASE_URL}?status=approved"
    url = f"{BASE_URL}"
    print("URL:", url)
    response = requests.get(url, headers=HEADERS)
    print("Status Code:", response.status_code)
    try:
        res = response.json()
        print("Applications:", json.dumps(res, indent=2))
    except Exception:
        print("Raw response:", response.text)

def get_application_status():
    """Get - Application Status using task id"""
    print("\n--- Application Status---")
    task_id = input("Enter Task ID to know status of application: ").strip()
    url = f"{BASE_URL}/{task_id}?wait=true"
    response = requests.get(url, headers=HEADERS)
    print("Status Code:", response.status_code)
    try:
        res = response.json()
        print("Response:", json.dumps(res, indent=2))
    except Exception:
        print("Raw response:", response.text)

def cancel_application():
    """DELETE - Cancel an application by ID"""
    print("\n--- Cancel Application ---")
    task_id = input("Enter Task ID to cancel: ").strip()
    url = f"{BASE_URL}/{task_id}"
    response = requests.put(url, headers=HEADERS)
    print("Status Code:", response.status_code)
    try:
        res = response.json()
        print("Response:", json.dumps(res, indent=2))
    except Exception:
        print("Raw response:", response.text)


def main():
    while True:
        print("\n========== Loan Application Poster ==========")
        print("1  Create new loan application (POST)")
        print("2️  Get applications Status (GET)")
        print("3  List all applications (GET)")
        print("4  Cancel application (DELETE)")
        print("5  Exit")
        choice = input("\nSelect an option (1-5): ").strip()

        if choice == "1":
            create_application()
        elif choice == "2":
            get_application_status()
        elif choice == "3":
            list_applications()
        elif choice == "4":
            cancel_application()
        elif choice == "5":
            print("Exiting...")
            break
        else:
            print("❌ Invalid option. Please choose 1–4.")


if __name__ == "__main__":
    main()
