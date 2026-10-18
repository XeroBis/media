import { registerLocaleData } from '@angular/common';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import localeFr from '@angular/common/locales/fr';
import {
  ApplicationConfig,
  inject,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { TitleStrategy, provideRouter, withComponentInputBinding } from '@angular/router';
import { provideTranslateLoader, provideTranslateService } from '@ngx-translate/core';

import { routes } from './app.routes';
import { authInterceptor } from './auth/auth.interceptor';
import { Language, StaticLoader, TranslatedTitleStrategy } from './i18n/language';

// For DatePipe in French ("sept. 2026").
registerLocaleData(localeFr);

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withComponentInputBinding()),
    { provide: TitleStrategy, useClass: TranslatedTitleStrategy },
    provideHttpClient(withInterceptors([authInterceptor])),
    provideTranslateService({
      fallbackLang: 'en',
      lang: 'en',
      // A factory, not the class: ngx-translate detects classes with
      // /^class\s/, which misses minified `class{…}` in prod builds.
      loader: provideTranslateLoader(() => new StaticLoader()),
    }),
    // The UI renders in the account language from the first paint.
    provideAppInitializer(() => inject(Language).init()),
  ],
};
