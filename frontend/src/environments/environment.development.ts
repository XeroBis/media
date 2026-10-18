export const environment = {
  production: false,
  apiUrl: 'http://localhost:8300/api',
  // No vps-edge/auth-service in dev — the backend runs with REQUIRE_AUTH=false
  // (see backend/core/auth.py) and requireAuth below skips the login
  // guard/refresh flow entirely, matching that.
  authServiceUrl: 'http://localhost:8100',
  csrfCookieName: 'csrf_token',
  requireAuth: false,
};
