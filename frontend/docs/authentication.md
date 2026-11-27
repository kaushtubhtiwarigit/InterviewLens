# Frontend Authentication Implementation

## Overview

The frontend authentication system provides secure login/registration, token management, and protected routes using React Context API and React Router.

## Components

### 1. AuthContext (`src/contexts/AuthContext.tsx`)

React Context providing authentication state and methods throughout the app.

**State:**
- `user`: Current user object (id, email, full_name, created_at)
- `token`: JWT access token
- `isAuthenticated`: Boolean indicating if user is logged in
- `isLoading`: Boolean for initial auth check

**Methods:**
- `login(email, password)`: Authenticate user and store token
- `register(email, password, fullName)`: Create new account
- `logout()`: Clear auth state and token

**Features:**
- Automatic token loading from localStorage on mount
- Automatic user profile fetching with stored token
- Token validation and cleanup on failure

**Usage:**
```tsx
import { useAuth } from '../contexts/AuthContext';

function MyComponent() {
  const { user, isAuthenticated, login, logout } = useAuth();
  
  if (!isAuthenticated) {
    return <div>Please log in</div>;
  }
  
  return <div>Welcome, {user.full_name}!</div>;
}
```

---

### 2. ProtectedRoute (`src/components/ProtectedRoute.tsx`)

Wrapper component that restricts access to authenticated users only.

**Features:**
- Loading spinner during auth check
- Automatic redirect to `/login` if not authenticated
- Preserves intended destination for post-login redirect (future enhancement)

**Usage:**
```tsx
<Route
  path="/dashboard"
  element={
    <ProtectedRoute>
      <DashboardPage />
    </ProtectedRoute>
  }
/>
```

---

### 3. LoginPage (`src/pages/LoginPage.tsx`)

User login interface with email/password authentication.

**Features:**
- Email and password input fields
- Form validation (required fields)
- Error display for failed login attempts
- Loading state during authentication
- Link to registration page
- Automatic redirect to dashboard on success

**UI Elements:**
- Gradient background
- Centered card layout
- Feature highlights
- Accessible form inputs with labels

---

### 4. RegisterPage (`src/pages/RegisterPage.tsx`)

User registration interface for creating new accounts.

**Features:**
- Full name, email, and password fields
- Password confirmation with validation
- Minimum password length requirement (6 characters)
- Password match validation
- Error display
- Loading state
- Link to login page
- Automatic login after successful registration

**Validation Rules:**
- Full name: Required, must not be empty
- Email: Required, must be valid email format
- Password: Minimum 6 characters
- Confirm Password: Must match password field

---

### 5. DashboardPage (`src/pages/DashboardPage.tsx`)

Main authenticated dashboard (placeholder for now).

**Features:**
- Navigation bar with user name and logout button
- Welcome message
- Quick stats cards (placeholder)
- Action cards for starting interviews and viewing history

**Current Stats (Placeholder):**
- Total Interviews: 0
- Average Score: -
- Best Category: -

**Actions:**
- Start New Interview (to be implemented)
- View History (to be implemented)

---

## Authentication Flow

### Registration Flow

1. User fills out registration form
2. Frontend validates inputs (password length, match, etc.)
3. POST request to `/api/auth/register` with:
   ```json
   {
     "email": "user@example.com",
     "password": "password123",
     "full_name": "John Doe"
   }
   ```
4. Backend creates user and returns token + user data
5. Frontend stores token in localStorage
6. User state updated in AuthContext
7. Redirect to dashboard

### Login Flow

1. User enters email and password
2. Frontend validates inputs
3. POST request to `/api/auth/login` with credentials
4. Backend validates and returns token + user data
5. Frontend stores token in localStorage
6. User state updated in AuthContext
7. Redirect to dashboard

### Auto-Login Flow (Page Refresh)

1. App loads, AuthContext initializes
2. Check localStorage for `access_token`
3. If token exists, GET request to `/api/auth/me` with token
4. If valid, user state populated
5. If invalid, token cleared
6. `isLoading` set to false, rendering begins

### Logout Flow

1. User clicks logout button
2. `logout()` method called
3. User and token state cleared
4. Token removed from localStorage
5. Redirect to login page

---

## Security Considerations

### Token Storage

**Current:** localStorage
- Persists across browser sessions
- Simple to implement
- Vulnerable to XSS attacks

**Best Practices Applied:**
- Token only sent in Authorization headers
- HTTPS required in production
- Token expiration handled server-side

**Future Enhancements:**
- Consider httpOnly cookies for enhanced security
- Implement refresh token rotation
- Add CSRF protection

### Token Usage

All authenticated API requests include the token:

```typescript
const response = await fetch('/api/endpoint', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
```

### Error Handling

- Invalid tokens trigger automatic logout
- 401 responses handled globally (future enhancement)
- Network errors display user-friendly messages

---

## Routing

### App Routes (`src/App.tsx`)

```tsx
<Routes>
  {/* Public routes */}
  <Route path="/login" element={<LoginPage />} />
  <Route path="/register" element={<RegisterPage />} />
  
  {/* Protected routes */}
  <Route
    path="/dashboard"
    element={
      <ProtectedRoute>
        <DashboardPage />
      </ProtectedRoute>
    }
  />
  
  {/* Redirects */}
  <Route path="/" element={<Navigate to="/dashboard" replace />} />
  <Route path="*" element={<Navigate to="/dashboard" replace />} />
</Routes>
```

**Route Behavior:**
- `/` → Redirects to `/dashboard`
- `/dashboard` → Protected, redirects to `/login` if not authenticated
- `/login`, `/register` → Public, accessible by all
- Unknown routes → Redirect to `/dashboard`

---

## Styling

Uses **Tailwind CSS** for consistent, responsive design.

**Color Scheme:**
- Primary: Blue 600 (`bg-blue-600`)
- Background: Gray 50 (`bg-gray-50`)
- Gradients: Blue to Indigo (`from-blue-50 to-indigo-100`)

**Components:**
- Form inputs: Bordered with focus states
- Buttons: Solid with hover effects
- Cards: White background with shadows
- Error messages: Red background with borders

---

## API Integration

### Base URL

Currently hardcoded: `http://localhost:8000`

**Future Enhancement:** Use environment variables

```typescript
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
```

### Endpoints Used

1. **POST `/api/auth/register`**
   - Body: `{ email, password, full_name }`
   - Returns: `{ access_token, token_type, user }`

2. **POST `/api/auth/login`**
   - Body: `{ email, password }`
   - Returns: `{ access_token, token_type, user }`

3. **GET `/api/auth/me`**
   - Headers: `Authorization: Bearer <token>`
   - Returns: `{ id, email, full_name, created_at }`

---

## Testing

### Manual Testing

1. **Register Flow:**
   ```
   Navigate to http://localhost:5173/register
   Fill in: name, email, password
   Click "Create Account"
   Should redirect to dashboard
   ```

2. **Login Flow:**
   ```
   Navigate to http://localhost:5173/login
   Enter credentials
   Click "Sign In"
   Should redirect to dashboard
   ```

3. **Protected Route:**
   ```
   Clear localStorage
   Navigate to http://localhost:5173/dashboard
   Should redirect to /login
   ```

4. **Auto-Login:**
   ```
   Log in
   Refresh page
   Should remain logged in
   ```

5. **Logout:**
   ```
   Click logout button
   Should redirect to /login
   Navigate to /dashboard
   Should redirect to /login
   ```

### Error Scenarios

- **Invalid credentials:** Display error message
- **Passwords don't match:** Display error
- **Network error:** Display error message
- **Token expired:** Auto-logout and redirect

---

## Future Enhancements

### 1. Remember Me

```tsx
<input
  type="checkbox"
  checked={rememberMe}
  onChange={(e) => setRememberMe(e.target.checked)}
/>
```

Store preference and implement different token expiration.

### 2. Password Reset

```tsx
<Link to="/forgot-password">Forgot password?</Link>
```

Implement email-based password reset flow.

### 3. Social Login

```tsx
<button onClick={loginWithGoogle}>
  Sign in with Google
</button>
```

OAuth integration with providers.

### 4. Profile Management

- Update profile information
- Change password
- Upload profile picture
- Email verification

### 5. Session Management

- Display active sessions
- Logout from all devices
- Session timeout warnings

### 6. Improved Security

- Implement refresh tokens
- Use httpOnly cookies
- Add CSRF tokens
- Rate limiting on login attempts

---

## Troubleshooting

### "Network Error" on Login

**Cause:** Backend not running or CORS issue

**Solution:**
```bash
# Start backend
cd backend
uvicorn app.main:app --reload

# Check CORS settings in backend/app/main.py
```

### Token Not Persisting

**Cause:** localStorage not working

**Solution:**
- Check browser privacy settings
- Verify localStorage is enabled
- Check for browser extensions blocking storage

### Infinite Redirect Loop

**Cause:** Auth state not updating properly

**Solution:**
- Clear localStorage
- Check AuthContext initialization
- Verify API responses

### "User Not Found" After Login

**Cause:** Database not seeded or user doesn't exist

**Solution:**
```bash
# Recreate database
cd backend
python create_db.py
```

---

## Code Examples

### Custom Hook for API Calls

```tsx
function useAuthenticatedFetch() {
  const { token } = useAuth();
  
  return async (url: string, options: RequestInit = {}) => {
    return fetch(url, {
      ...options,
      headers: {
        ...options.headers,
        'Authorization': `Bearer ${token}`
      }
    });
  };
}
```

### Conditional Rendering Based on Auth

```tsx
function Navigation() {
  const { isAuthenticated, user } = useAuth();
  
  return (
    <nav>
      {isAuthenticated ? (
        <>
          <span>Welcome, {user?.full_name}</span>
          <LogoutButton />
        </>
      ) : (
        <>
          <Link to="/login">Login</Link>
          <Link to="/register">Register</Link>
        </>
      )}
    </nav>
  );
}
```

---

## References

- [React Context API](https://react.dev/learn/passing-data-deeply-with-context)
- [React Router Authentication](https://reactrouter.com/en/main/start/concepts#authentication)
- [JWT Best Practices](https://auth0.com/blog/a-look-at-the-latest-draft-for-jwt-bcp/)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
