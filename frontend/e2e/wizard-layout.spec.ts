import { expect, test, type Page } from '@playwright/test';

const widths = [390, 820, 1051, 1280, 1920];

async function checkLayout(page: Page) {
  const geometry = await page.locator('.wizard-progress li').evaluateAll(items => items.map(item => {
    const marker = item.querySelector('.step-marker')!;
    const label = item.querySelector('.step-short')!.getBoundingClientRect().width
      ? item.querySelector('.step-short')! : item.querySelector('.step-label')!;
    const rect = marker.getBoundingClientRect();
    const caption = label.getBoundingClientRect();
    const icon = marker.querySelector('svg')?.getBoundingClientRect();
    return {
      x: rect.x, y: rect.y, width: rect.width, height: rect.height,
      radius: getComputedStyle(marker).borderRadius, labelY: caption.y,
      labelOffset: Math.abs(caption.x + caption.width / 2 - rect.x - 18),
      iconOffset: icon ? Math.max(Math.abs(icon.x + icon.width / 2 - rect.x - 18),
        Math.abs(icon.y + icon.height / 2 - rect.y - 18)) : 0,
    };
  }));
  expect(geometry).toHaveLength(5);
  const [first, second] = geometry;
  for (const [index, mark] of geometry.entries()) {
    expect(mark).toMatchObject({ width: 36, height: 36, radius: '50%', y: first.y, labelY: first.labelY });
    expect(mark.labelY).toBeGreaterThanOrEqual(mark.y + mark.height);
    expect(mark.labelOffset).toBeLessThan(1);
    expect(mark.iconOffset).toBeLessThan(1);
    expect(Math.abs(mark.x - first.x - index * (second.x - first.x))).toBeLessThan(1);
  }
  expect(await page.evaluate(() => {
    const header = document.querySelector('.header-content')!;
    return header.scrollWidth <= header.clientWidth && document.documentElement.scrollWidth <= innerWidth;
  })).toBe(true);
}

for (const lang of ['az', 'en']) {
  for (const theme of ['dark', 'light']) {
    test(`booking step geometry · ${lang} · ${theme}`, async ({ page }) => {
      await page.addInitScript(({ lang, theme }) => {
        localStorage.setItem('sb-language', lang);
        localStorage.setItem('sb-theme', theme);
      }, { lang, theme });
      await page.goto('/book');
      await expect(page.locator('html')).toHaveAttribute('lang', lang);
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
      const wizard = page.locator('.wizard-progress');
      await expect(wizard.locator('.step-marker')).toHaveCount(5);
      for (const width of widths) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 960 });
        await checkLayout(page);
      }
      // A read-only walkthrough. Stop before personal details or any reservation request.
      await page.locator('.booking-layout select').selectOption({ index: 1 });
      await page.locator('.booking-layout [type=submit]').click();
      await expect(wizard.locator('.step-done svg')).toHaveCount(1);
      for (const width of widths) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 960 });
        await checkLayout(page);
        if (process.env.SB_WIZARD_SHOTS) {
          await page.screenshot({ path: `${process.env.SB_WIZARD_SHOTS}/book-${lang}-${theme}-${width}.png`,
            fullPage: true, animations: 'disabled' });
        }
      }
    });
  }
}
