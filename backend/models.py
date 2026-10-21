import os
import json
from datetime import datetime
# pyrefly: ignore [missing-import]
from pymongo import MongoClient
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

# MongoDB Connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["dbatu_extractor"]

reports_collection = db["extracted_reports"]
users_collection = db["users"]
history_collection = db["conversion_history"]

class ExtractedReport:
    """Helper class to replace the SQLAlchemy ExtractedReport model"""
    def __init__(self, year, semester, department, academic_year, result_type, total_students=0, pass_count=0, fail_count=0):
        self.year = year
        self.semester = semester
        self.department = department
        self.academic_year = academic_year
        self.result_type = result_type
        self.total_students = total_students
        self.pass_count = pass_count
        self.fail_count = fail_count
        self.report_data_json = "{}"
        self.created_at = datetime.utcnow()

    def set_report_data(self, data_dict):
        self.report_data_json = json.dumps(data_dict)

    def get_report_data(self):
        return json.loads(self.report_data_json) if self.report_data_json else {}

    def save(self):
        doc = {
            "year": self.year,
            "semester": self.semester,
            "department": self.department,
            "academic_year": self.academic_year,
            "result_type": self.result_type,
            "total_students": self.total_students,
            "pass_count": self.pass_count,
            "fail_count": self.fail_count,
            "report_data_json": self.report_data_json,
            "created_at": self.created_at
        }
        result = reports_collection.insert_one(doc)
        return str(result.inserted_id)
