import { describe, expect, test } from 'vitest';
import { calendarDay, dateLabel, dayOffset, localDay, money, parseQapik, parseToken, profession, timeInput, timeLabel, toMinutes } from './format';

describe('business time', () => {
  test('uses Baku dates and clock time across UTC midnight', () => {
    expect(localDay(new Date('2026-10-02T21:45:00Z'))).toBe('2026-10-03');
    expect(timeLabel('2026-10-02T21:45:00Z', 'en')).toBe('01:45');
    expect(dayOffset('2028-02-28', 2)).toBe('2028-03-01');
  });
  test('handles end-of-day working hours and rejects invalid times', () => {
    expect(timeInput(1440)).toBe('24:00');
    expect(toMinutes('24:00')).toBe(1440);
    expect(toMinutes('09:15')).toBe(555);
    expect(toMinutes('24:15')).toBeNull();
    expect(toMinutes('09:99')).toBeNull();
  });
  test('prints Azerbaijani dates and English dates in Baku business time', () => {
    expect(dateLabel('2026-12-04T10:00:00Z', 'az')).toBe('4 dekabr 2026, 14:00');
    expect(dateLabel('2026-12-04T10:00:00Z', 'en')).toBe('4 Dec 2026, 14:00');
    expect(calendarDay('2026-12-04', 'az', false)).toBe('4 dekabr');
  });
});

test('formats and parses exact qəpik in both languages', () => {
  expect(money(2500, 'az')).toBe('25,00\u00a0₼');
  expect(money(-2500, 'en')).toBe('−AZN\u00a025.00');
  expect(parseQapik('12,34')).toBe(1234);
  expect(parseQapik('0.10')).toBe(10);
  expect(parseQapik('1e3')).toBeNull();
  expect(parseQapik('1.001')).toBeNull();
});

test('localizes standard professions and honors explicitly translated titles', () => {
  expect(profession('Nail technician', '', 'az')).toBe('Dırnaq ustası');
  expect(profession('Barber', 'Saqqal ustası', 'az')).toBe('Saqqal ustası');
  expect(profession('Stylist', '', 'en')).toBe('Stylist');
});

describe('tracking links', () => {
  const token = 'Z'.repeat(43);
  test('accepts only full private tokens and booking tracking links', () => {
    expect(parseToken(token)).toBe(token);
    expect(parseToken('https://booking.example.test/track#' + token)).toBe(token);
    expect(parseToken('https://booking.example.test/track?token=' + token)).toBeNull();
    expect(parseToken('https://booking.example.test/#' + token)).toBeNull();
    expect(parseToken('javascript:evil#' + token)).toBeNull();
  });
});
