import type { NamedService } from './types';

export const ZONE = 'Asia/Baku';
export const locale = (language: string) => language === 'az' ? 'az-AZ' : 'en-GB';
const AZ_MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avqust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr'];
const AZ_DAYS = ['Bazar ertəsi', 'Çərşənbə axşamı', 'Çərşənbə', 'Cümə axşamı', 'Cümə', 'Şənbə', 'Bazar'];
const AZ_SHORT_DAYS = ['B.e.', 'Ç.a.', 'Çər.', 'C.a.', 'Cüm.', 'Şən.', 'Baz.'];
const dateParts = new Intl.DateTimeFormat('en-GB', { timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit' });
export const localDay = (value = new Date()) => {
  const parts = Object.fromEntries(dateParts.formatToParts(value).map(({ type, value }) => [type, value]));
  return [parts.year, parts.month, parts.day].join('-');
};
export const dayOffset = (day: string, offset: number) => {
  const value = new Date(day + 'T12:00:00Z');
  value.setUTCDate(value.getUTCDate() + offset);
  return value.toISOString().slice(0, 10);
};
export function calendarDay(day: string, language: string, includeYear = true) {
  const [year, month, number] = day.split('-');
  if (language === 'az') return [Number(number), AZ_MONTHS[Number(month) - 1], includeYear ? year : ''].join(' ').trim();
  return new Intl.DateTimeFormat(locale(language), { timeZone: 'UTC', day: 'numeric',
    month: 'short', year: includeYear ? 'numeric' : undefined }).format(new Date(day + 'T12:00:00Z'));
}
export function weekdayLabel(index: number, language: string, short = false) {
  return language === 'az' ? (short ? AZ_SHORT_DAYS : AZ_DAYS)[index]
    : new Intl.DateTimeFormat(locale(language), { timeZone: 'UTC', weekday: short ? 'short' : 'long' })
      .format(new Date(Date.UTC(2026, 0, 5 + index)));
}
export function dateLabel(value: string, language: string) {
  return calendarDay(localDay(new Date(value)), language) + ', ' + timeLabel(value, language);
}
export const timeLabel = (value: string, language: string) => new Intl.DateTimeFormat(locale(language),
  { timeZone: ZONE, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(value));
export function money(value: number, language: string) {
  const magnitude = Math.abs(value);
  const whole = Math.floor(magnitude / 100).toLocaleString('en-GB');
  const fraction = String(magnitude % 100).padStart(2, '0');
  const sign = value < 0 ? '−' : '';
  return language === 'az' ? sign + whole.replaceAll(',', '\u202f') + ',' + fraction + '\u00a0₼'
    : sign + 'AZN\u00a0' + whole + '.' + fraction;
}

export function parseQapik(input: FormDataEntryValue | null): number | null {
  if (typeof input !== 'string') return null;
  const match = /^(\d{1,7})(?:[.,](\d{1,2}))?$/.exec(input.trim());
  if (!match) return null;
  const value = Number(match[1]) * 100 + Number((match[2] ?? '').padEnd(2, '0'));
  return value <= 100_000_000 ? value : null;
}

export function profession(title: string, explicit: string, language: string) {
  if (language !== 'az') return title;
  const titles: Record<string, string> = {
    stylist: 'Saç ustası', 'hair stylist': 'Saç ustası', barber: 'Bərbər', colorist: 'Saç rəngləmə ustası',
    'nail technician': 'Dırnaq ustası', 'barber and stylist': 'Bərbər və saç ustası', 'beauty specialist': 'Gözəllik mütəxəssisi',
  };
  return explicit || titles[title.toLowerCase().trim()] || title;
}
export const serviceName = (service: NamedService, language: string) => language === 'az' ? service.name_az : service.name_en;
export const timeInput = (minutes: number) =>
  [Math.floor(minutes / 60), minutes % 60].map((value) => String(value).padStart(2, '0')).join(':');
export function toMinutes(value: string) {
  if (value === '24:00') return 1440;
  const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(value);
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}
export function parseToken(value: string) {
  const candidate = value.trim();
  const pattern = /^[A-Za-z0-9_-]{43}$/;
  if (pattern.test(candidate)) return candidate;
  try {
    const link = new URL(candidate);
    const token = link.hash.slice(1);
    return /^https?:$/.test(link.protocol) && link.pathname === '/track' && pattern.test(token) ? token : null;
  } catch { return null; }
}
