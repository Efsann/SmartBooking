import { expect, test, type Page } from '@playwright/test';
import { dayOffset, localDay } from '../src/format';

const errors = new WeakMap<Page, string[]>();

test.beforeEach(async ({ page }) => {
  const issues: string[] = [];
  errors.set(page, issues);
  page.on('pageerror', (error) => issues.push(error.message));
  page.on('requestfailed', (request) => {
    const reason = request.failure()?.errorText ?? '';
    if (!reason.includes('ERR_ABORTED')) issues.push(request.url() + ' ' + reason);
  });
  page.on('response', (response) => {
    if (response.status() >= 400 && !(response.status() === 401 && response.url().endsWith('/api/auth/me'))) {
      issues.push(response.url() + ' ' + response.status());
    }
  });
  page.on('console', (message) => {
    if (message.type() !== 'error') return;
    if (message.location().url.endsWith('/api/auth/me') && /401/.test(message.text())) return;
    issues.push(message.text());
  });
  await page.addInitScript(() => { if (!localStorage.getItem('sb-theme')) localStorage.setItem('sb-theme', 'light'); });
});

test.afterEach(async ({ page }) => {
  expect(errors.get(page), 'Unexpected browser console or runtime errors').toEqual([]);
});

test('a customer books, reschedules, and cancels privately on mobile', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.getByRole('link', { name: 'Book an appointment' }).last().click();
  await expect(page.getByRole('heading', { name: 'Find an appointment' })).toBeVisible();
  const services = page.getByRole('combobox', { name: 'Service', exact: true });
  const classic = await services.locator('option').filter({ hasText: 'Classic haircut' }).getAttribute('value');
  await services.selectOption(classic!);
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByLabel('Staff member', { exact: true }).selectOption({ label: 'Aylin Mammadova' });
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByLabel('Date', { exact: true }).fill(dayOffset(localDay(), 1));
  await page.getByRole('radio').first().check();
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByRole('textbox', { name: 'Full name' }).fill('Browser Test');
  await page.getByRole('textbox', { name: 'Phone number' }).fill('+994501000123');
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByRole('button', { name: 'Request appointment' }).click();
  await expect(page.getByRole('heading', { name: 'Appointment requested' })).toBeVisible();
  const link = await page.getByLabel('Private tracking link').inputValue();
  expect(new URL(link).hash).toMatch(/^#[a-zA-Z0-9_-]{43}$/);
  await page.goto(link);
  await expect(page.getByText('Pending', { exact: true })).toBeVisible();
  await expect(page.getByText('+994501000123')).toHaveCount(0);
  await page.getByRole('button', { name: 'Reschedule', exact: true }).click();
  await page.getByLabel('Date', { exact: true }).fill(dayOffset(localDay(), 2));
  await page.getByRole('radio').first().check();
  const changed = page.waitForResponse((response) => response.url().endsWith('/api/track/reschedule'));
  await page.getByRole('button', { name: 'Save changes' }).click();
  expect((await changed).status()).toBe(200);
  await expect(page.getByRole('button', { name: 'Reschedule', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Cancel visit' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Confirm', exact: true }).click();
  await expect(page.locator('.tracking-result').getByText('Cancelled', { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('navigation, language, theme, and invalid tracking work', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Azərbaycanca' }).click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'az');
  await page.getByRole('button', { name: 'Tünd mövzuya keç' }).click();
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.getByRole('heading', { name: 'Özünüzə qulluq üçün vaxt ayırın.' })).toBeVisible();
  await page.locator('#public-navigation').getByRole('link', { name: 'Xidmətlər və qiymətlər' }).click();
  await page.getByLabel('Kateqoriya', { exact: true }).selectOption({ label: 'Rəngləmə və qulluq' });
  await page.getByLabel('Xidmət axtarın').fill('melir');
  await expect(page.getByRole('heading', { name: 'Qismən melir' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Sıfıra keçid' })).toHaveCount(0);
  await page.locator('#public-navigation').getByRole('link', { name: 'Canlı növbə', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Canlı növbəyə qoşulun' })).toBeVisible();
  await page.locator('#public-navigation').getByRole('link', { name: 'Rezervasiyanı izlə' }).click();
  await page.getByLabel('İzləmə keçidi və ya kodu').fill('invalid');
  await page.getByRole('button', { name: 'Vəziyyəti yoxla' }).click();
  await expect(page.getByRole('alert')).toContainText('Düzgün izləmə');
});

test('the owner signs in, opens the calendar, configures pricing and uses the QR', async ({ page, request }) => {
  expect((await request.get('/api/admin/customers')).status()).toBe(401);
  const password = process.env.E2E_PASSWORD;
  if (!password) throw new Error('Set E2E_PASSWORD to the password of the seeded test owner');
  await page.goto('/admin');
  await page.getByLabel('Email').fill('owner@example.test');
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Reservation status distribution' })).toBeVisible();
  if (process.env.SB_SCREENSHOTS) {
    await page.locator('.metrics-v11').first().screenshot({ path: process.env.SB_SCREENSHOTS + '/dashboard-en-light.png', animations: 'disabled' });
    await page.locator('.dashboard-charts').screenshot({ path: process.env.SB_SCREENSHOTS + '/dashboard-charts-en-light.png', animations: 'disabled' });
  }
  await page.getByRole('button', { name: 'Custom', exact: true }).click();
  await expect(page.getByLabel('From', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Month', exact: true }).click();
  await page.getByRole('button', { name: 'Calendar', exact: true }).click();
  await expect(page.locator('.fc')).toBeVisible();
  await page.getByRole('button', { name: 'Services & pricing' }).click();
  await page.getByRole('button', { name: 'Add', exact: true }).click();
  await page.getByLabel('English name').fill('Browser test service');
  await page.getByLabel('Azerbaijani name').fill('Brauzer test xidməti');
  await page.getByLabel('Price (AZN)').fill('18.50');
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByText('Browser test service', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Booking QR' }).click();
  await expect(page.getByRole('img', { name: 'QR code for the SmartBooking appointment page' })).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Download QR code' }).click();
  expect((await download).suggestedFilename()).toBe('smartbooking-qr.png');
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page.getByRole('heading', { name: 'Staff sign-in' })).toBeVisible();
});

test('mobile Azerbaijani administration and public queue display work in dark mode', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/display');
  await page.getByRole('button', { name: 'Azərbaycanca' }).click();
  await page.getByRole('button', { name: 'Tünd mövzuya keç' }).click();
  await expect(page.getByRole('heading', { name: 'Növbə ekranı' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Gözləyən biletlər' })).toBeVisible();
  await expect(page.getByText(/Demo Guest|[+]994/)).toHaveCount(0);
  await page.goto('/admin');
  await page.getByLabel('E-poçt').fill('owner@example.test');
  await page.getByLabel('Şifrə').fill(process.env.E2E_PASSWORD!);
  await page.getByRole('button', { name: 'Daxil ol', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'İdarə paneli' })).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.getByRole('button', { name: 'Naviqasiyanı aç və ya bağla' }).click();
  await page.getByRole('button', { name: 'Maliyyə', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Maliyyə', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Xalis mənfəət' })).toBeVisible();
  await page.getByRole('button', { name: 'Xərc əlavə et' }).click();
  await page.getByLabel('Məbləğ (AZN)').fill('12.34');
  const category = page.locator('select[name=category_id]').first();
  await category.selectOption({ label: 'Supplies' });
  await page.getByLabel('Təsvir', { exact: true }).fill('Browser expense check');
  await page.getByRole('button', { name: 'Yadda saxla', exact: true }).click();
  await expect(page.getByText('Browser expense check')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.getByRole('button', { name: 'Naviqasiyanı aç və ya bağla' }).click();
  await page.getByRole('button', { name: 'Təqvim', exact: true }).click();
  await expect(page.locator('.fc-toolbar-title')).toHaveText(/^[a-zçğəıöşü]+ \d{4}$/i);
  await expect(page.locator('.fc-col-header-cell-cushion').first()).toHaveText('B.e.');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

for (const viewport of [{ width: 1440, height: 900 }, { width: 1280, height: 800 }, { width: 820, height: 1180 }, { width: 390, height: 844 }]) {
  test(`public routes fit at ${viewport.width}px and preserve language and theme`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Make time for a little care.' })).toBeVisible();
    await expect(page.locator('.welcome-visual')).toBeVisible();
    if (viewport.width <= 1050) {
      await page.getByRole('button', { name: 'Main menu' }).click();
      await expect(page.locator('#public-navigation')).toBeVisible();
      await page.keyboard.press('Escape');
      await expect(page.locator('#public-navigation')).toBeHidden();
    }
    await page.getByRole('button', { name: 'Azərbaycanca' }).click();
    await page.getByRole('button', { name: 'Tünd mövzuya keç' }).click();
    await page.goto('/services');
    await expect(page.locator('html')).toHaveAttribute('lang', 'az');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    const price = page.locator('.service-card').filter({ hasText: 'Klassik saç kəsimi' }).locator('.money');
    expect(await price.textContent()).toBe('25,00\u00a0₼');
    expect(await price.evaluate((element) => getComputedStyle(element).whiteSpace)).toBe('nowrap');
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (process.env.SB_SCREENSHOTS && viewport.width === 1440) {
      await page.screenshot({ path: process.env.SB_SCREENSHOTS + '/services-az-dark.png', animations: 'disabled' });
      await page.goto('/');
      await expect(page.getByRole('heading', { name: 'Özünüzə qulluq üçün vaxt ayırın.' })).toBeVisible();
      await page.getByRole('button', { name: 'English' }).click();
      await page.getByRole('button', { name: 'Switch to light theme' }).click();
      await page.screenshot({ path: process.env.SB_SCREENSHOTS + '/landing-en-light.png', animations: 'disabled' });
    }
  });
}

test('Azerbaijani desktop navigation keeps links and preferences on screen', async ({ page }) => {
  await page.goto('/services');
  await page.getByRole('button', { name: 'Azərbaycanca' }).click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'az');
  const header = page.locator('.header-content');
  for (const [width, fontSize] of [[1051, 16], [1280, 20]]) {
    await page.setViewportSize({ width, height: 800 });
    await page.evaluate(size => { document.documentElement.style.fontSize = size + 'px'; }, fontSize);
    await expect(header.locator('#public-navigation a').last()).toBeInViewport({ ratio: 1 });
    await expect(header.locator('.preferences')).toBeInViewport({ ratio: 1 });
    expect(await header.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
  }
});
