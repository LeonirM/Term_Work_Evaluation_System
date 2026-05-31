import sys
import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database connection settings (match with models.py)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = 'dbatu_extractor'

def make_admin(email):
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    users = db['users']
    
    email = email.lower()
    user = users.find_one({'email': email})
    
    if not user:
        print(f"Error: No user found with email '{email}'.")
        print("Please register on the frontend first before running this script.")
        return
    
    result = users.update_one({'email': email}, {'$set': {'role': 'super_admin'}})
    
    if result.modified_count > 0:
        print(f"Success! The account '{email}' is now a super_admin.")
        print("Please log out and log back in on the frontend to access the Admin Dashboard.")
    else:
        # Check if already super admin
        if user.get('role') == 'super_admin':
            print(f"The account '{email}' is already a super_admin.")
        else:
            print("Failed to update user role for an unknown reason.")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python make_admin.py <email>")
        print("Example: python make_admin.py admin@example.com")
        sys.exit(1)
        
    email_arg = sys.argv[1]
    make_admin(email_arg)
