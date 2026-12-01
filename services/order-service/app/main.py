
import os                                      # COPY + READ: Access environment variables
import time                                    # COPY + READ: Get current Unix timestamp
from typing import Optional                   # COPY + READ: Allow None as a value

import jwt                                     # COPY + READ: PyJWT library

from fastapi import Depends, FastAPI, HTTPException  # COPY + READ: API, dependencies, errors
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel                 # COPY + READ: Validate request data


# ===============================================================
# PIECE 1: SETTINGS AND DEMO USERS
# ===============================================================

JWT_SECRET = os.getenv(
    "JWT_SECRET",
    "dev-only-secret-change-me"
)                                              # READ: Secret used to sign and verify JWTs
                                               # Production: use a securely configured secret

JWT_ALGORITHM = "HS256"                        # MUST KNOW: Same secret signs and verifies

TOKEN_TTL_SECONDS = int(
    os.getenv("TOKEN_TTL_SECONDS", "900")
)                                              # READ: 900 seconds = 15 minutes


USERS = {                                      # COPY + READ: Demo user database
    "alice": {
        "password": "alice-pass",
        "role": "customer"
    },
    "bob": {
        "password": "bob-pass",
        "role": "customer"
    },
    "admin": {
        "password": "admin-pass",
        "role": "admin"
    }
}

app = FastAPI(title="Order Service")           # COPY + READ: Create FastAPI application


class LoginRequest(BaseModel):                # READ + EXPLAIN: Pydantic request model
    username: str                              # Incoming username
    password: str                              # Incoming password


# ===============================================================
# PIECE 2: JWT CREATION
# ===============================================================

def create_token(username: str, role: str) -> str:  # WRITE: Generate token for a user

    now = int(time.time())                     # READ: Current Unix timestamp

    payload = {                                # WRITE: Prepare JWT claims
        "sub": username,                       # MUST KNOW: Subject = who owns the token
        "role": role,                          # MUST KNOW: User's role (custom claim)
        "iat": now,                            # MUST KNOW: Issued at time
        "exp": now + TOKEN_TTL_SECONDS         # MUST KNOW: Expiry timestamp
    }

    return jwt.encode(                         # MUST WRITE: Generate signed JWT
        payload,                               # User information and claims
        JWT_SECRET,                            # Secret signing key
        algorithm=JWT_ALGORITHM                # Signing algorithm = HS256
    )


# ===============================================================
# PIECE 3: THE TWO GATEKEEPERS
# ===============================================================

bearer_scheme = HTTPBearer(
    auto_error=False
)                                              # READ: Extract Bearer credentials
                                               # False = Our code handles missing credentials


def unauthorized(message: str) -> HTTPException:  # READ: Reusable 401 error function

    return HTTPException(
        status_code=401,                       # 401 = Identity problem
        detail=message,                        # Error message
        headers={"WWW-Authenticate": "Bearer"} # Tell client Bearer authentication is required
    )


# ---------------------------------------------------------------
# GATE 1: AUTHENTICATION — WHO ARE YOU?
# ---------------------------------------------------------------

def current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)
):                                              # READ: FastAPI injects Bearer credentials

    if creds is None:                           # WRITE: Check whether token is missing
        raise unauthorized("Missing token")     # Missing credentials = 401

    try:
        payload = jwt.decode(                   # MUST WRITE: Verify JWT and extract claims
            creds.credentials,                  # Actual JWT from Authorization header
            JWT_SECRET,                         # Secret used to verify signature
            algorithms=[JWT_ALGORITHM],        # MUST KNOW: Only allow HS256
            options={"require": ["exp", "sub"]} # Require expiry and subject claims
        )

    except jwt.ExpiredSignatureError:           # READ: Specific expired-token exception
        raise unauthorized("Token expired")    # Expired token = 401

    except jwt.InvalidTokenError:               # READ: Invalid signature, garbage, etc.
        raise unauthorized("Invalid token")    # Invalid token = 401

    if "role" not in payload:                   # WRITE: Application requires role claim
        raise unauthorized("Invalid token")

    return {
        "username": payload["sub"],             # Extract authenticated username
        "role": payload["role"]                 # Extract authenticated user's role
    }


# ---------------------------------------------------------------
# GATE 2: AUTHORIZATION — WHAT ARE YOU ALLOWED TO DO?
# ---------------------------------------------------------------

def require_admin(
    user: dict = Depends(current_user)          # READ: Authenticate user first
):

    if user["role"] != "admin":                 # WRITE: Check whether user is admin

        raise HTTPException(
            status_code=403,                    # 403 = Valid identity, insufficient permission
            detail="Admin role required"
        )

    return user                                # Admin passed authorization


# ===============================================================
# PIECE 4: API ENDPOINTS
# ===============================================================


# ---------------------------------------------------------------
# ENDPOINT 1: HEALTH CHECK
# ---------------------------------------------------------------

@app.get("/health")                             # COPY + READ: Register GET endpoint
def health():

    return {"status": "ok"}                     # Return service health status


# ---------------------------------------------------------------
# ENDPOINT 2: LOGIN — GENERATE JWT
# ---------------------------------------------------------------

@app.post("/auth/login")                        # WRITE: Register POST endpoint
def login(body: LoginRequest):                  # READ: Validate incoming JSON using Pydantic

    user = USERS.get(body.username)             # Find user in demo dictionary

    if user is None or user["password"] != body.password:  # WRITE: Validate credentials
        raise unauthorized("Invalid username or password") # Wrong credentials = 401

    return {
        "access_token": create_token(            # Generate JWT for authenticated user
            body.username,
            user["role"]
        ),
        "token_type": "bearer",                 # Authentication scheme
        "expires_in": TOKEN_TTL_SECONDS         # Token lifetime in seconds
    }


# ---------------------------------------------------------------
# ENDPOINT 3: USER PROFILE — ANY AUTHENTICATED USER
# ---------------------------------------------------------------

@app.get("/me")                                 # COPY + READ: Register GET endpoint
def me(user: dict = Depends(current_user)):     # WRITE: Require authentication

    return user                                # Return authenticated user's details


# ---------------------------------------------------------------
# ENDPOINT 4: ADMIN REPORTS — ADMIN ONLY
# ---------------------------------------------------------------

@app.get("/admin/reports")                      # COPY + READ: Register GET endpoint
def admin_reports(user: dict = Depends(require_admin)):  # WRITE: Require admin permission

    return {
        "report": "sales summary (demo)",
        "requested_by": user["username"]        # Return admin who requested the report
    }
