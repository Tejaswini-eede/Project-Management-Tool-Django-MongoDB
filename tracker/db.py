import pymongo

# Connect to your local MongoDB server
client = pymongo.MongoClient("mongodb://localhost:27017/")

# Create/Select your project management database
db = client["project_management_db"]

# Define collections (like tables)
projects_collection = db["projects"]
tasks_collection = db["tasks"]
comments_collection = db["comments"]