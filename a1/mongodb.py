from functools import lru_cache

from bson import ObjectId
from bson.errors import InvalidId
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from pymongo import MongoClient
from pymongo.errors import PyMongoError


@lru_cache(maxsize=4)
def _build_client(uri):
    return MongoClient(uri, serverSelectionTimeoutMS=5000)


def get_mongo_client():
    uri = getattr(settings, 'MONGODB_URI', None)
    if not uri:
        raise ImproperlyConfigured('Set MONGODB_URI in the .env file.')
    return _build_client(uri)


def get_database():
    db_name = getattr(settings, 'MONGODB_DATABASE', None)
    if not db_name:
        raise ImproperlyConfigured('Set MONGODB_DATABASE in the .env file.')
    return get_mongo_client()[db_name]


def get_student_collection():
    collection_name = getattr(settings, 'MONGODB_COLLECTION', 'students') or 'students'
    return get_database()[collection_name]


def parse_object_id(student_id):
    """Convert a string ID to a BSON ObjectId, or return None if invalid."""
    try:
        return ObjectId(student_id)
    except (InvalidId, TypeError):
        return None


def serialize_student(doc):
    """Return a template-safe copy of a MongoDB student document with string id."""
    if not doc:
        return None
    serialized = dict(doc)
    serialized['id'] = str(serialized.pop('_id', ''))
    return serialized


def check_mongo_connection():
    """Ping MongoDB and return (connected: bool, error_message: str | None)."""
    try:
        get_mongo_client().admin.command('ping')
        return True, None
    except (ImproperlyConfigured, PyMongoError) as exc:
        return False, str(exc)
