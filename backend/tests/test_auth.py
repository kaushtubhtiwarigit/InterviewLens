"""
Tests for authentication endpoints.
"""
import pytest
from fastapi import status


def test_register_user(client):
    """
    Test user registration endpoint.
    """
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123",
            "full_name": "Test User"
        }
    )
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "test@example.com"
    assert data["user"]["username"] == "testuser"


def test_register_duplicate_email(client):
    """
    Test that registering with duplicate email fails.
    """
    # Register first user
    client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser1",
            "password": "testpassword123"
        }
    )
    
    # Try to register with same email
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser2",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Email already registered" in response.json()["detail"]


def test_register_duplicate_username(client):
    """
    Test that registering with duplicate username fails.
    """
    # Register first user
    client.post(
        "/api/auth/register",
        json={
            "email": "test1@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    # Try to register with same username
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test2@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Username already taken" in response.json()["detail"]


def test_login_user(client):
    """
    Test user login with correct credentials.
    """
    # Register a user first
    client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    # Login with username
    response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["user"]["username"] == "testuser"


def test_login_with_email(client):
    """
    Test user login with email instead of username.
    """
    # Register a user first
    client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    # Login with email
    response = client.post(
        "/api/auth/login",
        json={
            "username": "test@example.com",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data


def test_login_wrong_password(client):
    """
    Test that login fails with incorrect password.
    """
    # Register a user first
    client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    
    # Try to login with wrong password
    response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "wrongpassword"
        }
    )
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_nonexistent_user(client):
    """
    Test that login fails for non-existent user.
    """
    response = client.post(
        "/api/auth/login",
        json={
            "username": "nonexistent",
            "password": "testpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user(client):
    """
    Test getting current user information with valid token.
    """
    # Register and get token
    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    token = register_response.json()["access_token"]
    
    # Get current user info
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"


def test_get_current_user_no_token(client):
    """
    Test that accessing protected endpoint without token fails.
    """
    response = client.get("/api/auth/me")
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_current_user_invalid_token(client):
    """
    Test that accessing protected endpoint with invalid token fails.
    """
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid_token_here"}
    )
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_update_user_info(client):
    """
    Test updating user information.
    """
    # Register and get token
    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    token = register_response.json()["access_token"]
    
    # Update user info
    response = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Updated Name"
        }
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["full_name"] == "Updated Name"


def test_update_password(client):
    """
    Test changing user password.
    """
    # Register and get token
    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "oldpassword123"
        }
    )
    token = register_response.json()["access_token"]
    
    # Change password
    response = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "oldpassword123",
            "new_password": "newpassword123"
        }
    )
    
    assert response.status_code == status.HTTP_200_OK
    
    # Try to login with new password
    login_response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "newpassword123"
        }
    )
    
    assert login_response.status_code == status.HTTP_200_OK
