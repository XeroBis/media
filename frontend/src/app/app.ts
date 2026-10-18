import { Component, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { TranslatePipe } from '@ngx-translate/core';

import { environment } from '../environments/environment';
import { Icon } from './shared/icon';

@Component({
  selector: 'app-root',
  imports: [Icon, RouterOutlet, RouterLink, RouterLinkActive, TranslatePipe],
  template: `
    <header class="app-header">
      <a routerLink="/library" class="brand" (click)="closeNav()">
        <svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true">
          <rect x="4" y="4" width="56" height="56" rx="14" fill="#4f46e5" />
          <path d="M26 20v24l20-12z" fill="#fff" />
        </svg>
        <h1>Media</h1>
      </a>
      <button
        type="button"
        class="nav-toggle-btn"
        [attr.aria-label]="'nav.toggleMenu' | translate"
        [attr.aria-expanded]="navOpen()"
        (click)="navOpen.set(!navOpen())"
      >
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <line x1="3" y1="6" x2="21" y2="6"></line>
          <line x1="3" y1="12" x2="21" y2="12"></line>
          <line x1="3" y1="18" x2="21" y2="18"></line>
        </svg>
      </button>
      <div class="nav-group">
        <nav aria-label="Main" [class.open]="navOpen()">
          <a routerLink="/library" routerLinkActive="active" (click)="closeNav()"><app-icon name="library" /> {{ 'nav.library' | translate }}</a>
          <a routerLink="/add" routerLinkActive="active" (click)="closeNav()"><app-icon name="plus" /> {{ 'nav.add' | translate }}</a>
        </nav>
        <a class="apps-link" [href]="appsUrl" [attr.aria-label]="'nav.backToApps' | translate" [title]="'nav.backToApps' | translate">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <rect x="3" y="3" width="7" height="7" rx="1.5"></rect>
            <rect x="14" y="3" width="7" height="7" rx="1.5"></rect>
            <rect x="3" y="14" width="7" height="7" rx="1.5"></rect>
            <rect x="14" y="14" width="7" height="7" rx="1.5"></rect>
          </svg>
        </a>
      </div>
    </header>
    <main class="app-content">
      <router-outlet />
    </main>
    <footer class="tmdb-credit" [innerHTML]="'credit' | translate"></footer>
  `,
  styles: `
    .app-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 2rem;
      padding: 0.85rem 1.75rem;
      min-height: 3.75rem;
      background: var(--color-surface);
      border-bottom: 1px solid var(--color-border);
      box-shadow: var(--shadow-sm);
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      z-index: 10;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.6rem;
      min-width: 0;
      color: var(--color-text);
      text-decoration: none;
    }
    .brand-mark {
      width: 1.5rem;
      height: 1.5rem;
      flex-shrink: 0;
    }
    h1 {
      font-size: 1.1rem;
      margin: 0;
      white-space: nowrap;
    }
    .nav-toggle-btn {
      display: none;
      align-items: center;
      justify-content: center;
      width: 2.25rem;
      height: 2.25rem;
      background: transparent;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-sm);
      color: var(--color-text);
      cursor: pointer;
      flex-shrink: 0;
    }
    .nav-group {
      display: flex;
      align-items: center;
      gap: 1.25rem;
    }
    nav {
      display: flex;
      align-items: center;
      gap: 1.5rem;
      a {
        display: flex;
        align-items: center;
        gap: 6px;
        text-decoration: none;
        color: var(--color-text-muted);
        font-weight: 600;
        font-size: 0.9rem;
        padding: 0.35rem 0;
        border-bottom: 2px solid transparent;
        transition: color 0.15s ease, border-color 0.15s ease;
        &:hover {
          color: var(--color-text);
        }
        &.active {
          color: var(--color-primary);
          border-bottom-color: var(--color-primary);
        }
      }
    }
    .apps-link {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 2.25rem;
      height: 2.25rem;
      border-radius: var(--radius-sm);
      color: var(--color-text-muted);
      flex-shrink: 0;
      transition: color 0.15s ease, background-color 0.15s ease;
      &:hover {
        color: var(--color-text);
        background: var(--color-border);
      }
    }
    .app-content {
      max-width: 1400px;
      margin: 0 auto;
      padding: 1.75rem;
      padding-top: calc(3.75rem + 1.75rem);
    }
    .tmdb-credit {
      max-width: 1080px;
      margin: 0 auto;
      padding: 0 1rem 2rem;
    }
    // Phones: the nav collapses behind a menu button, the apps link stays visible.
    @media (max-width: 720px) {
      .app-header {
        padding: 0.75rem 1rem;
        gap: 0.75rem;
      }
      .brand {
        margin-right: auto;
      }
      .nav-toggle-btn {
        display: flex;
        order: 1;
      }
      .nav-group {
        display: contents;
      }
      nav {
        display: none;
        &.open {
          display: flex;
          flex-direction: column;
          align-items: stretch;
          gap: 0;
          position: absolute;
          top: 100%;
          left: 0;
          right: 0;
          padding: 0.5rem 1rem 0.75rem;
          background: var(--color-surface);
          border-top: 1px solid var(--color-border);
          box-shadow: var(--shadow-sm);
        }
        a {
          padding: 0.6rem 0;
          border-bottom: 1px solid var(--color-border);
          &.active {
            border-bottom-color: var(--color-border);
          }
        }
      }
    }
    @media (max-width: 640px) {
      .app-content {
        padding: 1rem;
        padding-top: calc(3.75rem + 1rem);
      }
    }
  `,
})
export class App {
  // auth-service's home page lists every app in the ecosystem.
  protected readonly appsUrl = `${environment.authServiceUrl}/`;
  protected readonly navOpen = signal(false);

  protected closeNav(): void {
    this.navOpen.set(false);
  }
}
