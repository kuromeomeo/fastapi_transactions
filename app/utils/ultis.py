import json
from datetime import datetime

class DateTimeEncoder(json.JSONEncoder):
    # Convert datetime to ISO format string
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def serialize_transaction(doc):
    doc["_id"] = str(doc["_id"])
    return doc
