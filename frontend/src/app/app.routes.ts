import { Routes } from '@angular/router';

import { authGuard } from './auth/auth.guard';

export const routes: Routes = [
  // Public share-link routes (e.g. `shared/:token`) go here, outside the
  // authGuard-wrapped block below — see documentation/architecture.md.
  {
    path: '',
    canActivate: [authGuard],
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'library' },
      {
        path: 'library',
        title: 'pageTitle.library',
        loadComponent: () => import('./pages/library/library').then((m) => m.Library),
      },
      {
        path: 'library/:id',
        loadComponent: () => import('./pages/entry/entry').then((m) => m.EntryPage),
      },
      { path: 'add', title: 'pageTitle.add', loadComponent: () => import('./pages/add/add').then((m) => m.Add) },
    ],
  },
  { path: '**', redirectTo: '' },
];
