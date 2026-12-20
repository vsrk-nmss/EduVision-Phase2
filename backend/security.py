
from werkzeug.security import generate_password_hash, check_password_hash

# Available user roles
ROLES = ["student", "teacher", "admin"]


# Password hashing
def hash_password(password):
    return generate_password_hash(password)


# Password verification
def verify_password(password, hashed_password):
    return check_password_hash(hashed_password, password)


# User authentication
def authenticate_user(username, password, users):

    user = users.get(username)

    if not user:
        return None

    if verify_password(password, user["password"]):
        return user

    return None


# Role-based authorization
def check_permission(user, required_role):

    if not user:
        return False

    if required_role not in ROLES:
        return False

    if user.get("role") == "admin":
        return True

    return user.get("role") == required_role
