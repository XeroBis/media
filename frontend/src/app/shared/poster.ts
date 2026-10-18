import { Component, computed, inject, input, signal } from '@angular/core';

import { LocalTitlePipe } from '../i18n/language';
import { MediaApi } from '../media/media-api';
import { Icon } from './icon';
import { TYPE_ICON, hue } from '../media/labels';
import { MediaItem } from '../media/models';

/**
 * Rounded poster: the cached cover, or the generated hue placeholder.
 * Used as an attribute so the host can be a link: `<a appPoster [item]="…" routerLink="…">`.
 */
@Component({
  selector: '[appPoster]',
  imports: [Icon, LocalTitlePipe],
  host: { class: 'poster', '[style.--h]': 'hue()' },
  template: `
    @if (item().has_cover && !failed()) {
      <img [src]="coverUrl()" alt="" loading="lazy" (error)="failed.set(true)" />
    }
    @if (showType()) {
      <span class="pill"><app-icon [name]="icon[item().type]" /></span>
    }
    @if (showText()) {
      <strong>{{ item() | localTitle }}</strong>
      @if (item().creators) {
        <span class="who">{{ item().creators }}</span>
      }
    }
  `,
})
export class Poster {
  private readonly api = inject(MediaApi);

  readonly item = input.required<MediaItem>();
  /** Title/creator overlay (off for the detail page's big cover). */
  readonly showText = input(true);
  readonly showType = input(true);

  protected readonly failed = signal(false);
  protected readonly icon = TYPE_ICON;
  protected readonly hue = computed(() => hue(this.item()));
  protected readonly coverUrl = computed(() => this.api.coverUrl(this.item().id));
}
