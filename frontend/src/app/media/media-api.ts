import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, firstValueFrom } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  EntryDetail,
  EntryStatus,
  EntrySummary,
  EntryUpdate,
  LibraryFilters,
  MediaType,
  OwnedFormat,
  QuickAction,
  SearchResult,
  SessionInput,
} from './models';

/** The backend's `detail` message, or a translation key for a generic one (show it through `| translate`). */
export function errorMessage(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const detail = error.error?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg).replace(/^Value error, /, '');
    if (error.status === 0) return 'errors.unreachable';
  }
  return 'errors.generic';
}

@Injectable({ providedIn: 'root' })
export class MediaApi {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  private run<T>(request: Observable<T>): Promise<T> {
    return firstValueFrom(request);
  }

  coverUrl(mediaItemId: number): string {
    return `${this.api}/media/${mediaItemId}/cover`;
  }

  search(type: MediaType, q: string): Promise<SearchResult[]> {
    const params = new HttpParams().set('type', type).set('q', q);
    return this.run(this.http.get<SearchResult[]>(`${this.api}/search`, { params }));
  }

  addFromSearch(
    result: SearchResult,
    status: EntryStatus,
    owned_formats: OwnedFormat[],
  ): Promise<EntryDetail> {
    const body = {
      source: result.source,
      external_id: result.external_id,
      type: result.type,
      status,
      owned_formats,
    };
    return this.run(this.http.post<EntryDetail>(`${this.api}/library/from-search`, body));
  }

  addManual(body: {
    type: MediaType;
    title: string;
    creators: string | null;
    year: number | null;
    genres: string[];
    status: EntryStatus;
    owned_formats: OwnedFormat[];
  }): Promise<EntryDetail> {
    return this.run(this.http.post<EntryDetail>(`${this.api}/library/manual`, body));
  }

  library(filters: LibraryFilters): Promise<EntrySummary[]> {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(filters)) {
      if (value !== null && value !== undefined && value !== '') params = params.set(key, String(value));
    }
    return this.run(this.http.get<EntrySummary[]>(`${this.api}/library`, { params }));
  }

  genres(): Promise<string[]> {
    return this.run(this.http.get<string[]>(`${this.api}/library/genres`));
  }

  entry(id: number): Promise<EntryDetail> {
    return this.run(this.http.get<EntryDetail>(`${this.api}/library/${id}`));
  }

  update(id: number, changes: EntryUpdate): Promise<EntryDetail> {
    return this.run(this.http.patch<EntryDetail>(`${this.api}/library/${id}`, changes));
  }

  act(id: number, action: QuickAction): Promise<EntryDetail> {
    return this.run(this.http.post<EntryDetail>(`${this.api}/library/${id}/${action}`, {}));
  }

  remove(id: number): Promise<void> {
    return this.run(this.http.delete<void>(`${this.api}/library/${id}`));
  }

  addSession(id: number, session: SessionInput): Promise<EntryDetail> {
    return this.run(this.http.post<EntryDetail>(`${this.api}/library/${id}/sessions`, session));
  }

  updateSession(id: number, sessionId: number, session: SessionInput): Promise<EntryDetail> {
    return this.run(
      this.http.put<EntryDetail>(`${this.api}/library/${id}/sessions/${sessionId}`, session),
    );
  }

  deleteSession(id: number, sessionId: number): Promise<EntryDetail> {
    return this.run(
      this.http.delete<EntryDetail>(`${this.api}/library/${id}/sessions/${sessionId}`),
    );
  }
}
