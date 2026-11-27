# Authentication System Documentation

## Overview

InterviewLens uses JWT (JSON Web Token) based authentication for secure user access. The system provides user registration, login, and profile management endpoints.

## Security Features

- **Password Hashing**: All passwords are hashed using bcrypt before storage
- **JWT Tokens**: Stateless authentication using signed JWT tokens
- **Token Expiration**: Tokens expire after 24 hours by default (configurable)
- **Bearer Token Authentication**: Secure token transmission via HTTP Authorization header

## API Endpoints

### 1. Register New User

**Endpoint**: `POST /api/auth/register`

**Request Body**:
```json
{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "securepassword123",
  "full_name": "John Doe"
}
```

**Response** (201 Created):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "johndoe",
    "full_name": "John Doe",
    "is_active": true,
    "created_at": "2024-01-01T12:00:00"
  }
}
```

**Validation Rules**:
- Email must be valid format
- Username: 3-50 characters, unique
- Password: minimum 6 characters
- Full name: optional, max 100 characters

**Error Responses**:
- `400 Bad Request`: Email or username already exists
- `422 Unprocessable Entity`: Validation errors

---

### 2. Login

**Endpoint**: `POST /api/auth/login`

**Request Body**:
```json
{
  "username": "johndoe",
  "password": "securepassword123"
}
```

**Note**: The `username` field accepts either username or email address.

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "johndoe",
    "full_name": "John Doe",
    "is_active": true,
    "created_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses**:
- `401 Unauthorized`: Invalid username/email or password
- `403 Forbidden`: User account is inactive

---

### 3. Get Current User

**Endpoint**: `GET /api/auth/me`

**Headers**:
```
Authorization: Bearer <access_token>
```

**Response** (200 OK):
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "johndoe",
  "full_name": "John Doe",
  "is_active": true,
  "created_at": "2024-01-01T12:00:00"
}
```

**Error Responses**:
- `401 Unauthorized`: Invalid or expired token
- `403 Forbidden`: Missing token

---

### 4. Update User Profile

**Endpoint**: `PUT /api/auth/me`

**Headers**:
```
Authorization: Bearer <access_token>
```

**Request Body** (all fields optional):
```json
{
  "email": "newemail@example.com",
  "full_name": "John Updated Doe",
  "current_password": "oldpassword123",
  "new_password": "newpassword456"
}
```

**Password Change Requirements**:
- Both `current_password` and `new_password` must be provided
- Current password must be correct
- New password must be at least 6 characters

**Response** (200 OK):
```json
{
  "id": 1,
  "email": "newemail@example.com",
  "username": "johndoe",
  "full_name": "John Updated Doe",
  "is_active": true,
  "created_at": "2024-01-01T12:00:00"
}
```

**Error Responses**:
- `400 Bad Request`: Email already taken, or missing current password
- `401 Unauthorized`: Current password is incorrect

---

## Using JWT Tokens

### Token Structure

JWT tokens contain encoded user information:

```json
{
  "sub": 1,              // User ID
  "username": "johndoe",
  "exp": 1234567890      // Expiration timestamp
}
```

### Token Usage

Include the token in the Authorization header for all protected endpoints:

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Token Expiration

- Default expiration: 24 hours (1440 minutes)
- Configurable via `ACCESS_TOKEN_EXPIRE_MINUTES` environment variable
- Expired tokens return `401 Unauthorized`

---

## Implementation Details

### Password Hashing

- **Algorithm**: bcrypt
- **Library**: passlib with bcrypt backend
- **Salt**: Automatically generated per password
- **Verification**: Constant-time comparison

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hash password
hashed = pwd_context.hash("plaintext_password")

# Verify password
is_valid = pwd_context.verify("plaintext_password", hashed)
```

### JWT Token Generation

- **Library**: python-jose
- **Algorithm**: HS256 (HMAC with SHA-256)
- **Secret Key**: Loaded from environment variable

```python
from jose import jwt
from datetime import datetime, timedelta

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=1440)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
```

### Protected Endpoint Example

```python
from fastapi import Depends
from app.core.dependencies import get_current_user
from app.models.user import User

@router.get("/protected")
def protected_endpoint(current_user: User = Depends(get_current_user)):
    return {"message": f"Hello, {current_user.username}!"}
```

---

## Security Best Practices

### Production Configuration

1. **Change Secret Key**: Generate a strong, random secret key
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. **Use HTTPS**: Always use HTTPS in production to protect tokens in transit

3. **Secure Storage**: Never store tokens in localStorage if XSS is a concern
   - Use httpOnly cookies for web applications
   - Or secure storage mechanisms in mobile apps

4. **Token Refresh**: Consider implementing refresh tokens for better security
   - Short-lived access tokens (15 minutes)
   - Long-lived refresh tokens (7 days)

5. **Rate Limiting**: Implement rate limiting on authentication endpoints
   - Prevent brute force attacks
   - Limit registration attempts

### Password Requirements

Current requirements:
- Minimum length: 6 characters

Recommended for production:
- Minimum length: 12 characters
- Require uppercase, lowercase, numbers, and special characters
- Check against common password lists
- Implement password strength meter on frontend

---

## Testing

Run authentication tests:

```bash
cd backend
pytest tests/test_auth.py -v
```

Test coverage includes:
- User registration
- Duplicate email/username validation
- Login with username or email
- Invalid credentials handling
- Token-based authentication
- Profile updates
- Password changes

---

## Error Handling

All authentication errors follow standard HTTP status codes:

| Status Code | Meaning |
|------------|---------|
| 200 | Success |
| 201 | Created (registration) |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (invalid credentials or token) |
| 403 | Forbidden (inactive account or missing token) |
| 422 | Unprocessable Entity (validation error) |

Error response format:
```json
{
  "detail": "Human-readable error message"
}
```

---

## Frontend Integration

### Registration Example

```typescript
async function register(email: string, username: string, password: string) {
  const response = await fetch('http://localhost:8000/api/auth/register', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email, username, password })
  });
  
  const data = await response.json();
  
  if (response.ok) {
    // Store token
    localStorage.setItem('token', data.access_token);
    return data.user;
  } else {
    throw new Error(data.detail);
  }
}
```

### Login Example

```typescript
async function login(username: string, password: string) {
  const response = await fetch('http://localhost:8000/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ username, password })
  });
  
  const data = await response.json();
  
  if (response.ok) {
    localStorage.setItem('token', data.access_token);
    return data.user;
  } else {
    throw new Error(data.detail);
  }
}
```

### Authenticated Request Example

```typescript
async function fetchProtectedData() {
  const token = localStorage.getItem('token');
  
  const response = await fetch('http://localhost:8000/api/auth/me', {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  if (response.ok) {
    return await response.json();
  } else if (response.status === 401) {
    // Token expired, redirect to login
    window.location.href = '/login';
  }
}
```

---

## Environment Variables

Required environment variables for authentication:

```env
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

## Troubleshooting

### "Invalid authentication token"
- Token may be expired (24 hour default)
- Token may be malformed
- Secret key may have changed

### "User not found"
- User ID in token doesn't exist in database
- Database connection issue

### "Inactive user account"
- User's `is_active` flag is set to False
- Contact administrator to reactivate

### CORS Issues
- Ensure frontend origin is in `CORS_ORIGINS` list
- Check that credentials are being sent properly
