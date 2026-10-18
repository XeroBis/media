import { DOCUMENT } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Injectable, Pipe, PipeTransform, inject, signal } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { RouterStateSnapshot, TitleStrategy } from '@angular/router';
import { TranslateLoader, TranslateService, TranslationObject } from '@ngx-translate/core';
import { Observable, catchError, firstValueFrom, of } from 'rxjs';

import { environment } from '../../environments/environment';
import en from '../../i18n/en.json';
import fr from '../../i18n/fr.json';
import { MediaItem } from '../media/models';

export type Lang = 'en' | 'fr';

const TRANSLATIONS: Record<Lang, TranslationObject> = { en, fr };

/** Translations are bundled (two small JSON files), like pokemon_cards. */
export class StaticLoader implements TranslateLoader {
  getTranslation(lang: string): Observable<TranslationObject> {
    return of(TRANSLATIONS[lang as Lang] ?? TRANSLATIONS.en);
  }
}

/** `fr`, `fr-FR`… → `fr`; anything else (or nothing) → `en`. */
export function toLang(language: string | null | undefined): Lang {
  return language?.toLowerCase().startsWith('fr') ? 'fr' : 'en';
}

/**
 * The UI language: the account's language preference from auth-service
 * (`X-User-Language`, read back through `/api/users/me`), read-only here like
 * in pokemon_cards. English when unset or unavailable. Set once at startup.
 */
@Injectable({ providedIn: 'root' })
export class Language {
  private readonly http = inject(HttpClient);
  private readonly translate = inject(TranslateService);
  private readonly document = inject(DOCUMENT);

  readonly current = signal<Lang>('en');

  async init(): Promise<void> {
    const me = await firstValueFrom(
      this.http
        .get<{ language: string | null }>(`${environment.apiUrl}/users/me`)
        .pipe(catchError(() => of({ language: null }))),
    );
    const lang = toLang(me.language);
    this.current.set(lang);
    this.document.documentElement.lang = lang;
    await firstValueFrom(this.translate.use(lang));
  }
}

/** Route `title`s are translation keys: "Bibliothèque · Media". */
@Injectable({ providedIn: 'root' })
export class TranslatedTitleStrategy extends TitleStrategy {
  private readonly title = inject(Title);
  private readonly translate = inject(TranslateService);

  override updateTitle(snapshot: RouterStateSnapshot): void {
    const key = this.buildTitle(snapshot);
    this.title.setTitle(key ? `${this.translate.instant(key)} · Media` : 'Media');
  }
}

/** The title in the viewer's language: `title_fr` for French when known. */
export function localTitle(item: Pick<MediaItem, 'title' | 'title_fr'>, lang: Lang): string {
  return (lang === 'fr' && item.title_fr) || item.title;
}

@Pipe({ name: 'localTitle' })
export class LocalTitlePipe implements PipeTransform {
  // The language is fixed for the session, so a pure pipe is enough.
  private readonly lang = inject(Language).current;

  transform(item: Pick<MediaItem, 'title' | 'title_fr'>): string {
    return localTitle(item, this.lang());
  }
}

@Pipe({ name: 'localSynopsis' })
export class LocalSynopsisPipe implements PipeTransform {
  private readonly lang = inject(Language).current;

  transform(item: Pick<MediaItem, 'synopsis' | 'synopsis_fr'>): string | null {
    return (this.lang() === 'fr' && item.synopsis_fr) || item.synopsis;
  }
}
