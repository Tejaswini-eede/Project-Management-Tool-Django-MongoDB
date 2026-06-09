import pymongo
from bson.objectid import ObjectId

# Initialize connection explicitly
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["project_management_db"]

# Clear any legacy test parameters
db["projects"].delete_many({})
db["tasks"].delete_many({})

print("🧹 Database cleaned successfully.")

# 1. Insert a Mock Project Scope
project_data = {
    "name": "Alpha Portal Redesign",
    "description": "Migration of corporate workflows into a modular responsive architecture."
}
project_result = db["projects"].insert_one(project_data)
project_id = str(project_result.inserted_id)
print(f"📁 Mock Project Created with ID: {project_id}")

# 2. Add Baseline Tasks for Kanban Columns
mock_tasks = [
    {
        "project_id": project_id,
        "title": "Configure Database Layer",
        "description": "Establish cluster connection mappings for user profiles.",
        "status": "TODO"
    },
    {
        "project_id": project_id,
        "title": "Build UI Authentication",
        "description": "Implement token validation routines across landing pathways.",
        "status": "IN_PROGRESS"
    },
    {
        "project_id": project_id,
        "title": "Document API Schema",
        "description": "Generate comprehensive endpoint documentation.",
        "status": "DONE"
    }
]

db["tasks"].insert_one(mock_tasks[0])
db["tasks"].insert_one(mock_tasks[1])
db["tasks"].insert_one(mock_tasks[2])

print("✅ Successfully seeded 3 core development tasks into MongoDB clusters!")