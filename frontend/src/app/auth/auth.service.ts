import { HttpClient } from '@angular/common/http';
import { Injectable, Signal, inject, signal } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';

import { environment } from '../../environments/environment';

/** `?redirect=` back to auth-service's login page for the current URL. */
function loginRedirectUrl(): string {
  const target = window.location.href;
  return `${environment.authServiceUrl}/login?redirect=${encodeURIComponent(target)}`;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly _loggedIn = signal(!environment.requireAuth);
  readonly loggedIn: Signal<boolean> = this._loggedIn.asReadonly();

  // Owned here so a logout or failed refresh can kill it before another 401 attaches.
  ongoingRefresh$: Observable<unknown> | null = null;

  /** Hits auth-service's /me; used by the route guard to confirm a session is live. */
  checkSession(): Observable<boolean> {
    if (!environment.requireAuth) return of(true);
    return this.http
      .get(`${environment.authServiceUrl}/api/auth/me`, { withCredentials: true })
      .pipe(
        tap(() => this._loggedIn.set(true)),
        map(() => true),
        catchError(() => {
          this._loggedIn.set(false);
          return of(false);
        }),
      );
  }

  clearSession(): void {
    this.ongoingRefresh$ = null;
    this._loggedIn.set(false);
  }

  redirectToLogin(): void {
    window.location.href = loginRedirectUrl();
  }
}
