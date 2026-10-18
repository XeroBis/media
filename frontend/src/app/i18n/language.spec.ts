import { firstValueFrom } from 'rxjs';

import en from '../../i18n/en.json';
import fr from '../../i18n/fr.json';
import { StaticLoader, localTitle, toLang } from './language';

function keys(obj: object, prefix = ''): string[] {
  return Object.entries(obj).flatMap(([k, v]) =>
    typeof v === 'object' && v !== null ? keys(v, `${prefix}${k}.`) : [`${prefix}${k}`],
  );
}

describe('language', () => {
  it('maps account languages to en/fr', () => {
    expect(toLang('fr')).toBe('fr');
    expect(toLang('fr-FR')).toBe('fr');
    expect(toLang('en')).toBe('en');
    expect(toLang('de')).toBe('en');
    expect(toLang(null)).toBe('en');
  });

  it('shows the French title only to French viewers, falling back to the default', () => {
    const item = { title: 'Leviathan Wakes', title_fr: "L'Éveil du Léviathan" };
    expect(localTitle(item, 'fr')).toBe("L'Éveil du Léviathan");
    expect(localTitle(item, 'en')).toBe('Leviathan Wakes');
    expect(localTitle({ title: 'Piranesi', title_fr: null }, 'fr')).toBe('Piranesi');
  });

  it('has the same keys in English and French', () => {
    expect(keys(fr).sort()).toEqual(keys(en).sort());
  });

  it('falls back to English for an unknown language', async () => {
    expect(await firstValueFrom(new StaticLoader().getTranslation('de'))).toBe(en);
  });
});
